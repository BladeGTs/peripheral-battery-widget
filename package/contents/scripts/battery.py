#!/usr/bin/env python3
"""Read supported Logitech batteries; never apply Solaar device settings."""
import concurrent.futures
from datetime import datetime, timezone
from functools import cache
import json
import logging
import math
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time

DEVICES = {
    'mouse': ('Logitech G502 X LIGHTSPEED', '🖱'),
    'headset': ('Logitech PRO X 2 LIGHTSPEED', '🎧'),
}
PROBE_TIMEOUT = 12
ONLINE_INTERVAL = 60
RETRY_INTERVAL = 5
STATES = {
    'RECHARGING': 'charging', 'SLOW_RECHARGE': 'charging', 'ALMOST_FULL': 'charging',
    'FULL': 'full', 'DISCHARGING': 'discharging',
}
RESULT_STATES = {'charging', 'full', 'discharging', 'unknown', 'offline', 'error', 'timeout'}


def reading(kind, level=None, status='unknown', error=None):
    valid = isinstance(level, (int, float)) and not isinstance(level, bool) and math.isfinite(level) and 0 <= level <= 100
    return {
        'id': kind, 'name': DEVICES[kind][0], 'icon': DEVICES[kind][1],
        'percentage': round(level) if valid else None,
        'status': STATES.get(status, status if status in RESULT_STATES else 'unknown'),
        'error': error,
    }


def candidates(infos, kind):
    ids = ['C098', 'C547'] if kind == 'mouse' else ['0AF7']
    return sorted((i for i in infos if str(i.product_id).upper() in ids),
                  key=lambda i: ids.index(str(i.product_id).upper()))


@cache
def solaar():
    # The installed package carries the tested local runtime. Development uses .runtime.
    here = Path(__file__).resolve()
    runtime = here.parent / 'vendor'
    if not runtime.exists():
        runtime = here.parents[3] / '.runtime'
    sys.path.insert(0, str(runtime))
    from logitech_receiver import base, device, hidpp20
    from logitech_receiver.hidpp20_constants import SupportedFeature
    return base, device, hidpp20, SupportedFeature


def probe(kind):
    base, device, hidpp20, SupportedFeature = solaar()

    # A narrow API call avoids Device.battery()/persister and all settings callbacks.
    api = hidpp20.Hidpp20()
    infos = candidates(base.receivers_and_devices(), kind)
    failures = []
    for info in infos:
        current = None
        try:
            current = device.create_device(base, info)
            if current is None:
                failures.append('Не удалось открыть устройство')
                continue
            if str(info.product_id).upper() == 'C547':
                # This receiver's paired G502 X is at slot 1. Do not construct
                # Receiver: its constructor writes configuration-pending flags.
                current.number = 1
                current._protocol = None
                if not current.ping():
                    continue
                current.features = hidpp20.FeaturesArray(current)
                # Verify the paired model rather than report another mouse's battery.
                model = api.get_ids(current)
                if not model or '409F' not in str(model[1]).upper():
                    continue
            if not current.online:
                continue
            feature = (SupportedFeature.CENTURION_BATTERY_SOC if kind == 'headset'
                       else SupportedFeature.UNIFIED_BATTERY)
            result = api.get_battery(current, feature)
            if isinstance(result, tuple) and len(result) == 2:
                battery = result[1]
                return reading(kind, battery.level, getattr(battery.status, 'name', 'unknown'))
        except PermissionError:
            failures.append('Нет доступа к USB HID; проверьте права устройства')
        except Exception as exc:
            failures.append(f'{type(exc).__name__}: {exc}')
        finally:
            if current is not None:
                current.close()
    if failures:
        return reading(kind, status='error', error='; '.join(failures))
    return reading(kind, status='offline')


def probe_process(kind, run):
    try:
        result = run([sys.executable, str(Path(__file__).resolve()), '--probe', kind],
                     capture_output=True, text=True, timeout=PROBE_TIMEOUT, check=False)
        if result.returncode:
            return reading(kind, status='error', error=result.stderr.strip()[-500:] or 'Ошибка чтения')
        data = json.loads(result.stdout)
        if (not isinstance(data, dict) or data.get('id') != kind
                or data.get('status') not in RESULT_STATES
                or 'percentage' not in data):
            raise ValueError('Некорректный ответ устройства')
        normalized = reading(kind, data['percentage'], data['status'], data.get('error'))
        if data['percentage'] is not None and normalized['percentage'] is None:
            raise ValueError('Некорректный процент заряда')
        return normalized
    except subprocess.TimeoutExpired:
        return reading(kind, status='timeout', error='Устройство не ответило за 12 секунд')
    except (ValueError, OSError) as exc:
        return reading(kind, status='error', error=str(exc))


def snapshot(run=subprocess.run):
    # Separate processes bound USB waits and keep devices independent.
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        devices = list(pool.map(lambda kind: probe_process(kind, run), DEVICES))
    return {'version': 1, 'updated_at': datetime.now(timezone.utc).isoformat(), 'devices': devices}


class Monitor:
    """Only the main loop mutates state. Workers own their HID handles."""

    def __init__(self):
        self.devices = {kind: dict(reading(kind), updated_at=None) for kind in DEVICES}
        self.due = dict.fromkeys(DEVICES, 0)
        self.running = {}
        self.pending = set(DEVICES)

    def refresh(self):
        self.pending.update(DEVICES)
        for kind in self.due:
            if kind not in self.running:
                self.due[kind] = 0

    def publish(self, kind, result, emit):
        stamp = datetime.now(timezone.utc).isoformat(timespec='milliseconds')
        self.devices[kind] = dict(result, updated_at=stamp)
        self.pending.discard(kind)
        emit({'version': 1, 'updated_at': stamp, 'devices': list(self.devices.values()),
              'busy': bool(self.pending)})

    def schedule(self, now, start, emit):
        for kind in DEVICES:
            if now < self.due[kind]:
                continue
            if kind not in self.running:
                self.running[kind] = now
                self.due[kind] = now + PROBE_TIMEOUT
                start(kind)
            elif now >= self.running[kind] + 2 * PROBE_TIMEOUT:
                # An uninterruptible library call cannot be cancelled in Python.
                # Release every descriptor by exiting. The widget restarts us.
                raise TimeoutError(f'Завис опрос {kind}')
            else:
                self.due[kind] = self.running[kind] + 2 * PROBE_TIMEOUT
                self.publish(kind, reading(kind, status='timeout', error='Устройство не ответило за 12 секунд'), emit)
        return min(self.due.values())

    def finish(self, kind, result, now, emit):
        started = self.running.pop(kind)
        if now >= started + PROBE_TIMEOUT:
            # Discard late data and never overlap two queries for this device.
            if self.due[kind] == started + PROBE_TIMEOUT:
                self.publish(kind, reading(kind, status='timeout', error='Устройство не ответило за 12 секунд'), emit)
            self.due[kind] = now
            return
        online = result['percentage'] is not None and result['status'] not in ('offline', 'error', 'timeout')
        self.due[kind] = started + (ONLINE_INTERVAL if online else RETRY_INTERVAL)
        self.publish(kind, result, emit)


def watch():
    # Import on the main thread once, before concurrent HID access.
    solaar()
    events = queue.Queue()
    wake = {kind: threading.Event() for kind in DEVICES}

    def worker(kind):
        while True:
            wake[kind].wait()
            wake[kind].clear()
            try:
                result = probe(kind)
            except Exception as exc:
                result = reading(kind, status='error', error=f'{type(exc).__name__}: {exc}')
            events.put((kind, result))

    def commands():
        for line in sys.stdin:
            if line.strip() == 'refresh':
                events.put(('refresh', None))
        events.put(('stop', None))  # The owning widget closed its pipe.

    def emit(data):
        print(json.dumps(data, ensure_ascii=False), flush=True)

    for kind in DEVICES:
        threading.Thread(target=worker, args=(kind,), name=kind, daemon=True).start()
    threading.Thread(target=commands, daemon=True).start()
    monitor = Monitor()
    while True:
        deadline = monitor.schedule(time.monotonic(), lambda k: wake[k].set(), emit)
        try:
            kind, result = events.get(timeout=max(0, deadline - time.monotonic()))
        except queue.Empty:
            continue
        if kind == 'stop':
            return
        if kind == 'refresh':
            monitor.refresh()
        else:
            monitor.finish(kind, result, time.monotonic(), emit)


def main():
    logging.basicConfig(level=logging.ERROR, stream=sys.stderr)
    if sys.argv[1:] == ['--watch']:
        watch()
        return
    if len(sys.argv) == 3 and sys.argv[1] == '--probe' and sys.argv[2] in DEVICES:
        kind = sys.argv[2]
        try:
            data = probe(kind)
        except Exception as exc:
            data = reading(kind, status='error', error=f'{type(exc).__name__}: {exc}')
    elif len(sys.argv) == 1:
        data = snapshot()
    else:
        raise SystemExit('Usage: battery.py [--watch | --probe mouse|headset]')
    print(json.dumps(data, ensure_ascii=False))


if __name__ == '__main__':
    main()
