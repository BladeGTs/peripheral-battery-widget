# Сторонние компоненты

## Python-зависимости версии 0.2.0

`.runtime/` — снимок Python-пакетов, с которым в версии 0.1.x проверялись оба устройства. Папка исключена из Git и включается в полный архив релиза. Для сверки снимка выполните в корне проекта `sha256sum --check RUNTIME-SHA256.txt`.

| Компонент | Версия в снимке | Назначение | Лицензия в архиве |
| --- | --- | --- | --- |
| [Solaar](https://github.com/pwr-Solaar/Solaar) | Метаданные `1.1.20`, строка сборки `1.1.20-2-g892ff902` | HID++ и Centurion, обнаружение и чтение батареи | `.runtime/solaar-1.1.20.dist-info/licenses/LICENSE.txt` |
| [python-evdev](https://github.com/gvalkov/python-evdev) | `2.0.0` | Импортируемая зависимость Solaar | `.runtime/evdev-2.0.0.dist-info/licenses/LICENSE` |
| [python-xlib](https://github.com/python-xlib/python-xlib) | `0.33` | Импортируемая зависимость Solaar | `.runtime/python_xlib-0.33.dist-info/LICENSE` |

Строка сборки Solaar сама по себе не подтверждает соответствие определённому публичному коммиту. Для этого проекта upstream URL и полный исходный commit данной сборки пока не зафиксированы. Контрольные суммы позволяют сверить снимок, но не заменяют подтверждение происхождения или рецепт сборки upstream.

Solaar включает вспомогательные модули (`hidapi`, `hid_parser`, `keysyms` и другие файлы исходной поставки). В полном архиве сохраняются их исходники, заголовки и метаданные. Лицензии приведены в соответствующих файлах. Установщик убирает кэши Python, `bin` и `share`, сохраняя код и `.dist-info` с лицензиями.

## Плагин Qt

Файл `libbatteryprocess.so` — часть виджета под лицензией [GPL-2.0-or-later](LICENSE). Плагин использует `QProcess` и динамически связывается с системными библиотеками Qt 5.15 (`Qt5Core`, `Qt5Qml`). Библиотеки Qt в пакет не входят.

Готовый `.plasmoid` содержит собранный плагин. Исходный код [BatteryProcess.cpp](native/BatteryProcess.cpp) и [сценарий сборки](native/build.sh) входят в полный архив и доступны в Git. Для сборки нужны `g++` с поддержкой C++17, `pkg-config`, `moc` и заголовки Qt 5.

## Системные зависимости

Python, Qt с поддержкой SVG, KDE Frameworks, PyGObject/GTK, pyudev, PyYAML, psutil, dbus-python, pycairo, typing_extensions и шрифт Noto Color Emoji берутся из системы и не включаются в runtime-архив. Требования приведены в [INSTALLATION.md](docs/INSTALLATION.md).

## Переносимость

Файлы evdev `*.cpython-312-x86_64-linux-gnu.so` привязывают готовый снимок к CPython 3.12 и Linux x86_64. Для другой архитектуры или Python требуется отдельная сборка и повторная проверка. Не публикуйте этот файл как универсальный wheel или полностью автономное приложение.

При обновлении runtime нужно сохранить лицензии и метаданные, перепроверить API Centurion, аппаратные показания, тесты и обновить манифест. Выкладывайте runtime отдельным файлом GitHub Release. Не добавляйте его в Git через `git add -f`.
