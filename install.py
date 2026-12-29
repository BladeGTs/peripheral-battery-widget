#!/usr/bin/env python3
"""Install the applet for the current user, without touching Latte layouts."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
APPLET_ID = 'local.peripheral.battery'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime-source', type=Path, default=ROOT / '.runtime')
    parser.add_argument('--build', action='store_true', help='Build a .plasmoid in dist/ without installing')
    args = parser.parse_args()
    runtime = args.runtime_source.resolve()
    if not (runtime / 'logitech_receiver/centurion.py').is_file():
        raise SystemExit('Нужна проверенная копия Solaar с Centurion: --runtime-source /path/to/runtime')
    # Run the same interpreter as the widget; fail before changing the installed applet.
    check = 'from logitech_receiver import device, centurion; from gi.repository import GLib'
    env = dict(os.environ, PYTHONPATH=str(runtime))
    subprocess.run(['/usr/bin/python3', '-c', check], env=env, check=True)
    data_home = Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local/share'))
    installed = data_home / 'plasma/plasmoids' / APPLET_ID
    with tempfile.TemporaryDirectory(prefix='peripheral-battery-') as temp:
        package = Path(temp) / APPLET_ID
        shutil.copytree(ROOT / 'package', package, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        subprocess.run(['sh', ROOT / 'native/build.sh', package / 'contents/native'], check=True)
        shutil.copytree(runtime, package / 'contents/scripts/vendor',
                        ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'bin', 'share'))
        if args.build:
            version = json.loads((package / 'metadata.json').read_text())['KPlugin']['Version']
            archive = ROOT / 'dist' / f'peripheral-battery-widget-{version}.plasmoid'
            archive.parent.mkdir(exist_ok=True)
            with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as out:
                for path in sorted(package.rglob('*')):
                    if path.is_file():
                        out.write(path, path.relative_to(package))
            print(archive)
            return
        action = '--upgrade' if installed.exists() else '--install'
        subprocess.run(['kpackagetool5', '--type', 'Plasma/Applet', action, str(package)], check=True)
    print(f'Установлено: {installed}')
    print('В Latte Dock: Добавить виджеты → Заряд периферии → перетащить на панель.')


if __name__ == '__main__':
    main()
