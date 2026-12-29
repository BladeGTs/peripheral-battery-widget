import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'package/contents/scripts'
sys.path.insert(0, str(SCRIPTS))
import battery


class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.monitor = battery.Monitor()
        self.starts = []
        self.frames = []
        self.tick(0)

    def tick(self, now):
        return self.monitor.schedule(now, self.starts.append, self.frames.append)

    def finish(self, kind, now, level=None, status='offline'):
        self.monitor.finish(kind, battery.reading(kind, level, status), now, self.frames.append)

    def test_independent_results_and_timestamps(self):
        self.assertEqual(self.starts, ['mouse', 'headset'])
        self.finish('mouse', 1, 0, 'DISCHARGING')
        first = self.frames[0]
        self.assertTrue(first['busy'])
        self.assertEqual(first['devices'][0]['percentage'], 0)
        self.assertIsNone(first['devices'][1]['updated_at'])
        self.finish('headset', 4)
        second = self.frames[-1]
        self.assertFalse(second['busy'])
        self.assertEqual(first['devices'][0], second['devices'][0])
        self.assertIsNone(first['devices'][1]['updated_at'])
        self.assertEqual(self.tick(4.99), 5)
        self.tick(5)
        self.assertEqual(self.starts, ['mouse', 'headset', 'headset'])
        self.finish('headset', 5.5, 65, 'RECHARGING')
        self.assertEqual(self.tick(59.99), 60)
        self.tick(60)
        self.assertEqual(self.starts[-1], 'mouse')
        self.finish('mouse', 61)
        self.assertEqual(self.tick(61), 65)
        self.tick(65)
        self.assertEqual(self.starts[-2:], ['mouse', 'headset'])

    def test_manual_refresh_joins_inflight_probe(self):
        self.finish('mouse', 1, 80, 'FULL')
        self.monitor.refresh()
        self.monitor.refresh()
        self.tick(2)
        self.assertEqual(self.starts, ['mouse', 'headset', 'mouse'])
        self.finish('headset', 3)
        self.assertTrue(self.frames[-1]['busy'])
        self.finish('mouse', 4, 79, 'DISCHARGING')
        self.assertFalse(self.frames[-1]['busy'])
        self.assertEqual(self.tick(5), 5 + battery.PROBE_TIMEOUT)
        self.assertEqual(self.starts[-1], 'headset')

    def test_no_overlapping_retries_or_replay_of_late_result(self):
        self.finish('mouse', 1, 99, 'FULL')
        self.tick(5)
        self.tick(10)
        self.assertEqual(self.tick(12), 24)
        self.assertEqual(self.frames[-1]['devices'][1]['status'], 'timeout')
        self.assertEqual(self.frames[-1]['devices'][0]['percentage'], 99)
        self.assertEqual(self.starts.count('headset'), 1)
        self.finish('headset', 13, 35, 'DISCHARGING')
        self.assertEqual(self.frames[-1]['devices'][1]['status'], 'timeout')
        self.tick(13)
        self.assertEqual(self.starts.count('headset'), 2)
        self.finish('headset', 14, 33, 'DISCHARGING')
        self.assertEqual(self.frames[-1]['devices'][1]['percentage'], 33)

    def test_hung_worker_is_bounded(self):
        self.tick(12)
        self.assertEqual([x['status'] for x in self.frames[-1]['devices']], ['timeout', 'timeout'])
        with self.assertRaises(TimeoutError):
            self.tick(24)

    def test_error_or_missing_percentage_retries_after_five_seconds(self):
        self.finish('mouse', 1, status='error')
        self.finish('headset', 2, status='unknown')
        self.assertEqual(self.tick(4.9), 5)
        self.tick(5)
        self.assertEqual(self.starts, ['mouse', 'headset'] * 2)

    def test_watch_stream_refresh_and_eof_under_blocked_probe(self):
        # Exercise the actual pipes and threads without importing Solaar or touching USB.
        code = """
import battery, time
battery.solaar = lambda: None
def fake(kind):
    if kind == 'headset':
        time.sleep(60)
    return battery.reading(kind, 25, 'RECHARGING')
battery.probe = fake
battery.watch()
"""
        with subprocess.Popen([sys.executable, '-c', code], cwd=SCRIPTS,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as p:
            try:
                import select
                for i in range(2):
                    if i:
                        p.stdin.write('refresh\n')
                        p.stdin.flush()
                    self.assertTrue(select.select([p.stdout], [], [], 3)[0])
                    data = json.loads(p.stdout.readline())
                    self.assertEqual(data['devices'][0]['percentage'], 25)
                    self.assertIsNone(data['devices'][1]['updated_at'])
                p.stdin.close()
                self.assertEqual(p.wait(timeout=2), 0)
            finally:
                if p.poll() is None:
                    p.kill()


if __name__ == '__main__':
    unittest.main()
