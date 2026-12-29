# Установка и запуск

[← README](../README.md)

Для версии 0.2.0 выберите один способ установки. Готовый пакет `.plasmoid` уже содержит плагин Qt и библиотеки для чтения заряда. Для установки через `install.py` из полного архива или Git понадобятся инструменты сборки C++.

## Требования

Аппаратные проверки версии 0.1.x проводились на Ubuntu 24.04.2 LTS с Plasma 5.27.12, Latte Dock 0.10.77 и X11. Для версии 0.2.0 ориентируйтесь на следующую конфигурацию.

| Компонент | Требование |
| --- | --- |
| ОС | Linux x86_64 |
| Рабочий стол | KDE Plasma 5.27 |
| Qt / QML | Qt 5.15, модули QtQuick, QtQuick.Layouts, Plasma Core/Components |
| Панель | Latte Dock 0.10 или панель Plasma. Для отдельного окна Latte не нужен |
| Python | `/usr/bin/python3`, CPython 3.12 для готового runtime |
| Установка плазмоидов | `kpackagetool5` |
| Просмотр отдельно | `plasmawindowed` |
| Значки | Шрифт Noto Color Emoji и поддержка SVG в Qt 5 (`libqt5svg5` для молнии) |
| Python-зависимости системы | PyGObject/GTK3, pyudev, PyYAML, psutil, dbus-python, pycairo, typing_extensions |
| Runtime | [Снимок Solaar с Centurion, evdev и python-xlib](../THIRD_PARTY.md) |
| Доступ к устройствам | Доступ текущего пользователя к соответствующим `/dev/hidraw*` |

На Ubuntu 24.04 с установленным KDE добавьте системные зависимости.

```sh
sudo apt update
sudo apt install python3 python3-gi gir1.2-gtk-3.0 python3-pyudev \
  python3-yaml python3-psutil python3-dbus python3-cairo \
  python3-typing-extensions fonts-noto-color-emoji libqt5svg5 kpackagetool5 \
  plasma-workspace plasma-framework qml-module-qtquick2 \
  qml-module-qtquick-layouts qml-module-qtquick-controls2
```

В других дистрибутивах имена пакетов могут отличаться. Проверьте версии и наличие программ.

```sh
plasmashell --version
/usr/bin/python3 --version
command -v kpackagetool5 plasmawindowed
fc-match 'Noto Color Emoji'
```

Для установки **из полного архива или Git** дополнительно установите инструменты сборки плагина Qt 5.15.

```sh
sudo apt install g++ pkg-config qtbase5-dev qtbase5-dev-tools qtdeclarative5-dev
```

Все дальнейшие команды выполняйте **без sudo**. Установка действует только для текущего пользователя и не меняет раскладку Latte или настройки периферии. По умолчанию файлы попадают в `~/.local/share/plasma/plasmoids/local.peripheral.battery/`. Если задан `XDG_DATA_HOME`, используется его подкаталог `plasma/plasmoids/local.peripheral.battery/`.

## Вариант 1. Готовый пакет

Поместите `peripheral-battery-widget-0.2.0.plasmoid` и `SHA256SUMS` в одну папку. Выполните в ней проверку и убедитесь, что она прошла именно для устанавливаемого файла. Флаг `--ignore-missing` позволяет пропустить отсутствующий архив исходников.

```sh
sha256sum --ignore-missing --check SHA256SUMS
kpackagetool5 --type Plasma/Applet --install ./peripheral-battery-widget-0.2.0.plasmoid
```

Если пакет уже установлен, перейдите к разделу [«Обновление»](#обновление).

## Вариант 2. Полный архив

Возьмите `peripheral-battery-widget-local-0.2.0.tar.gz` и `SHA256SUMS` из одной сборки. В полном архиве есть исходники C++, сценарий сборки, папка `.runtime`, лицензии и манифест контрольных сумм. Автоматические архивы GitHub «Source code» содержат только Git-исходники.

```sh
sha256sum --ignore-missing --check SHA256SUMS
tar -xzf peripheral-battery-widget-local-0.2.0.tar.gz
cd peripheral-battery-widget
sha256sum --check RUNTIME-SHA256.txt
/usr/bin/python3 install.py
```

Установщик проверяет импорт зависимостей, собирает плагин Qt из `native/BatteryProcess.cpp`, формирует временную папку пакета и вызывает `kpackagetool5`.

## Вариант 3. Git-исходники

Замените `OWNER` и `REPOSITORY` на имена владельца и репозитория.

```sh
git clone https://github.com/OWNER/REPOSITORY.git peripheral-battery-widget
cd peripheral-battery-widget
```

В Git нет `.runtime`. Скопируйте её из распакованного полного архива той же версии. В командах ниже замените `/path/to/release` на путь к папке с распакованным проектом.

```sh
cp -a /path/to/release/peripheral-battery-widget/.runtime .runtime
sha256sum --check RUNTIME-SHA256.txt
/usr/bin/python3 install.py
```

Для установки можно передать путь к снимку напрямую.

```sh
/usr/bin/python3 install.py --runtime-source /path/to/release/peripheral-battery-widget/.runtime
```

Для прямого запуска скрипта и тестов с библиотекой Solaar из клона нужна `.runtime` в его корне. Номер версии Solaar сам по себе не гарантирует совместимость с API Centurion.

## Добавление и запуск

1. Откройте режим редактирования панели Latte.
2. Выберите «Добавить виджеты».
3. Найдите «Заряд периферии» и перетащите на панель.
4. Наведите указатель на виджет, чтобы увидеть состояние каждого устройства и время последней проверки.

Нажатие левой кнопкой сразу запрашивает заряд обоих устройств. Если проверка уже началась, виджет использует её результат. Интервалы и список устройств заданы в исходниках. Отдельного окна настроек нет.

Чтобы проверить виджет в отдельном окне, выполните

```sh
plasmawindowed local.peripheral.battery
```

Каждый открытый экземпляр запускает через `QProcess` один процесс `/usr/bin/python3 -u battery.py --watch` с двумя потоками опроса Solaar. При закрытии виджета плагин закрывает канал ввода процесса. Получив EOF, процесс завершается. Системный сервис и сетевое соединение не нужны.

Для одноразового чтения JSON из папки проекта с `.runtime` выполните

```sh
/usr/bin/python3 package/contents/scripts/battery.py
```

## Обновление

Для готового пакета проверьте контрольную сумму и выполните обновление.

```sh
sha256sum --ignore-missing --check SHA256SUMS
kpackagetool5 --type Plasma/Applet --upgrade ./peripheral-battery-widget-0.2.0.plasmoid
```

При установке из исходников повторите шаги для полного архива или Git. Установщик сам выберет обновление существующего пакета.

Заново откройте виджет, чтобы загрузить новую версию. Если панель сохранила в памяти старый QML или плагин, завершите редактирование панели и перезапустите Latte обычным способом.

## Удаление

Сначала удалите виджет с панели, затем удалите пакет.

```sh
kpackagetool5 --type Plasma/Applet --remove local.peripheral.battery
```

Исходники проекта и скачанные архивы остаются на диске. Виджет не создаёт системный сервис или задачу автозапуска.
