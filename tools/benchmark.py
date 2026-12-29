#!/usr/bin/python3
"""Measure the Linux battery backend and its children, excluding Plasma and this sampler."""
from collections import Counter
import json
import os
from pathlib import Path
import resource
import select
import signal
import subprocess
from time import monotonic

import psutil

SCRIPT = Path(__file__).resolve().parents[1] / 'package/contents/scripts/battery.py'
CPUS = psutil.cpu_count()
WARMUP = 10
STATES = {'charging', 'full', 'discharging', 'unknown', 'offline', 'error', 'timeout'}


def child_cpu():
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return usage.ru_utime + usage.ru_stime


def tree_sample(root):
    # The once command has two children. Skip processes that finished mid-sample.
    mib = cpu = 0
    for process in [root, *root.children(recursive=True)]:
        try:
            t = process.cpu_times()
            cpu += t.user + t.system + t.children_user + t.children_system
            mib += process.memory_full_info().pss / 2**20
        except psutil.NoSuchProcess:
            continue
    return cpu, mib


def stats(cpu, seconds, samples):
    return dict(seconds=round(seconds, 3), cpu_s=round(cpu, 4),
                cpu_one_pct=round(100 * cpu / seconds, 4),
                cpu_machine_pct=round(100 * cpu / seconds / CPUS, 5),
                pss_mean_mib=round(sum(samples) / len(samples), 2),
                pss_peak_mib=round(max(samples), 2))


def collect(process, watch, seconds, start, before):
    root = psutil.Process(process.pid)
    pending = b''
    events, samples, last = [], [], {}
    deadline = start + (seconds if watch else 20)
    next_sample, warm = start, None
    while True:
        now = monotonic()
        if now >= deadline:
            if not watch:
                raise TimeoutError('Battery command exceeded 20 seconds')
            cpu, _ = tree_sample(root)  # Exclude shutdown from the watch measurement.
            end = monotonic()
            process.stdin.close()
            break
        if now >= next_sample:
            measured, pss = tree_sample(root)
            if watch and warm is None and now - start >= WARMUP:
                warm = (now, measured, len(samples))
            samples.append(pss)
            next_sample = now + (0.5 if watch else 0.05)
        if not select.select([process.stdout], [], [], max(0, min(deadline, next_sample) - monotonic()))[0]:
            continue
        chunk = os.read(process.stdout.fileno(), 65536)
        if not chunk:
            if watch:
                raise RuntimeError('Watcher exited before EOF')
            break
        pending += chunk
        while b'\n' in pending:
            line, pending = pending.split(b'\n', 1)
            data = json.loads(line)
            for device in data['devices']:
                kind, status = device['id'], device['status']
                stamp = device.get('updated_at') if watch else data['updated_at']
                if not stamp or last.get(kind) == stamp:
                    continue
                if kind not in ('mouse', 'headset') or status not in STATES:
                    raise ValueError('Unexpected device or status')
                last[kind] = stamp
                events.append((round(monotonic() - start, 3), kind, status))

    if process.wait(timeout=3) != 0 or len(last) != 2 or pending:
        raise RuntimeError('Backend failed or did not return both devices')
    if not watch:
        end, cpu = monotonic(), child_cpu() - before
    result = dict(logical_cpus=CPUS, elapsed_s=round(end - start, 3),
                  **stats(cpu, end - start if watch else 60, samples),
                  counts=Counter(event[1] for event in events), events=events)
    if warm:
        at, baseline, first = warm
        result['after_warmup'] = stats(cpu - baseline, end - at, samples[first:])
        result['warmup_s'] = round(at - start, 3)
    if not watch:
        # PSS samples describe the active part only. It is zero between runs.
        result['pss_60s_mean_mib'] = round(sum(samples) / len(samples) * (end - start) / 60, 2)
    return result


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=['once', 'watch'], required=True)
    parser.add_argument('--script', type=Path, default=SCRIPT)
    parser.add_argument('--seconds', type=int, default=120, help='watch duration, including 10 s warm-up')
    args = parser.parse_args()
    if args.seconds <= 0 or not args.script.is_file():
        parser.error('Supply a positive duration and an existing script')
    watch = args.mode == 'watch'
    cmd = ['/usr/bin/python3', '-u', str(args.script)] + (['--watch'] if watch else [])
    before, start = child_cpu(), monotonic()
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, start_new_session=True) as process:
        try:
            report = collect(process, watch, args.seconds, start, before)
        except BaseException:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            raise
    print(json.dumps(dict(mode=args.mode, **report), indent=2))


if __name__ == '__main__':
    main()
