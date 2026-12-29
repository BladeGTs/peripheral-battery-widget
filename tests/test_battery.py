import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'package/contents/scripts/battery.py'
sys.path.insert(0, str(SCRIPT.parent))


class BatteryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = __import__('battery') if SCRIPT.exists() else None

    def module_or_skip(self):
        if self.module is None:
            self.skipTest('backend not implemented')
        return self.module

    def test_zero_is_real_charge(self):
        b = self.module_or_skip()
        self.assertEqual(b.reading('mouse', 0, 'DISCHARGING')['percentage'], 0)

    def test_empty_battery_enum_is_zero(self):
        from enum import IntEnum
        class Approximation(IntEnum):
            EMPTY = 0
        b = self.module_or_skip()
        self.assertEqual(b.reading('mouse', Approximation.EMPTY, 'DISCHARGING')['percentage'], 0)

    def test_real_solaar_empty_battery_decoder(self):
        runtime = SCRIPT.parents[3] / '.runtime'
        if not runtime.exists():
            self.skipTest('local Solaar runtime is not available')
        sys.path.insert(0, str(runtime))
        from logitech_receiver.hidpp20 import decipher_battery_unified
        decoded = decipher_battery_unified(bytes([0, 0, 0, 0]))[1]
        b = self.module_or_skip()
        self.assertEqual(b.reading('mouse', decoded.level, decoded.status.name)['percentage'], 0)

    def test_invalid_levels_are_unknown(self):
        b = self.module_or_skip()
        for value in (None, -1, 101, True, '43', float('nan')):
            with self.subTest(value=value):
                self.assertIsNone(b.reading('headset', value, 'DISCHARGING')['percentage'])

    def test_charge_states(self):
        b = self.module_or_skip()
        for raw, expected in [('RECHARGING', 'charging'), ('FULL', 'full'),
                              ('DISCHARGING', 'discharging'), ('SLOW_RECHARGE', 'charging'), ('ALMOST_FULL', 'charging'),
                              ('INVALID_BATTERY', 'unknown'), ('future-status', 'unknown')]:
            with self.subTest(raw=raw):
                self.assertEqual(b.reading('mouse', 43, raw)['status'], expected)

    def test_timeout_does_not_hide_other_device(self):
        b = self.module_or_skip()
        def run(args, **kwargs):
            if args[-1] == 'mouse':
                raise subprocess.TimeoutExpired(args, kwargs['timeout'])
            return subprocess.CompletedProcess(args, 0, json.dumps(b.reading('headset', 43, 'DISCHARGING')), '')
        result = b.snapshot(run=run)
        self.assertEqual([d['id'] for d in result['devices']], ['mouse', 'headset'])
        self.assertIsNone(result['devices'][0]['percentage'])
        self.assertEqual(result['devices'][0]['status'], 'timeout')
        self.assertEqual(result['devices'][1]['percentage'], 43)

    def test_failed_probe_discards_output(self):
        b = self.module_or_skip()
        for returncode, stdout in [(1, '{"percentage":100}'), (0, 'garbled'),
                                   (0, '[]'), (0, '{"id":"headset","percentage":999}')]:
            with self.subTest(stdout=stdout, returncode=returncode):
                def run(args, **kwargs):
                    return subprocess.CompletedProcess(args, returncode, stdout, 'failure')
                data = b.snapshot(run=run)
                self.assertTrue(all(d['percentage'] is None for d in data['devices']))
                self.assertTrue(all(d['status'] == 'error' for d in data['devices']))

    def test_usb_priority_and_exact_device_filter(self):
        from types import SimpleNamespace as Info
        b = self.module_or_skip()
        infos = [Info(product_id='C547'), Info(product_id='C08B'), Info(product_id='C098'), Info(product_id='0AF7')]
        self.assertEqual([i.product_id for i in b.candidates(infos, 'mouse')], ['C098', 'C547'])
        self.assertEqual([i.product_id for i in b.candidates(infos, 'headset')], ['0AF7'])


if __name__ == '__main__':
    unittest.main()
