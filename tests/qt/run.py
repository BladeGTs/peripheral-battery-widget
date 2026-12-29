"""Headless Qt 5 integration test. Only the fake worker runs in this test."""
from pathlib import Path
import shutil
import subprocess
import tempfile

here = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / 'ui').mkdir()
    shutil.copy(here / 'test.qml', root / 'ui')
    shutil.copy(here / 'fake.py', root / 'fake worker.py')
    subprocess.run(['sh', here.parents[1] / 'native/build.sh', root / 'native'], check=True)
    flags = subprocess.check_output(['pkg-config', '--cflags', '--libs', 'Qt5Qml', 'Qt5Core'], text=True)
    subprocess.run(['g++', '-std=c++17', '-fPIC', here / 'main.cpp', '-o', root / 'test',
                    *flags.split()], check=True)
    subprocess.run([root / 'test'], cwd=root, timeout=8, check=True)
    pids = (root / 'pids').read_text().splitlines()
    if len(pids) != 3 or any(Path('/proc', pid).exists() for pid in pids):
        raise AssertionError(f'Expected three reaped processes, got PIDs {pids}')
    print('PASS: Qt startup, refresh, stop, crash, restart, destruction and child cleanup')
