# Разработка и сборка

[← README](../README.md)

Для сборки нужны [системные зависимости и локальная папка .runtime](INSTALLATION.md). Для тестов дополнительно установите Node.js и инструменты Qt 5.

```sh
sudo apt install git nodejs qtdeclarative5-dev-tools
```

## Структура

| Файлы | Назначение |
| --- | --- |
| `package/metadata.json` | Идентификатор и версия для Plasma |
| `package/contents/scripts/battery.py` | Чтение Solaar, планировщик и JSON |
| `package/contents/ui/main.qml` | Жизненный цикл процесса, реакция на обновления |
| `package/contents/ui/BatteryStrip.qml`, `charging.svg`, `Status.js` | Отображение, молния и проверка актуальности |
| `native/` | Локальный плагин QML с QProcess и сценарий сборки |
| `install.py` | Подготовка пакета для установки и сборки |
| `tools/benchmark.py` | Замеры CPU и пропорциональной резидентной памяти (PSS) |
| `tests/` | Тесты Python, JavaScript, Qt и экран тестовых состояний |

## Проверки

Выполните из корня проекта.

```sh
/usr/bin/python3 -m unittest discover -s tests -v
node tests/test-status.js
/usr/bin/python3 tests/qt/run.py
qmllint package/contents/ui/main.qml package/contents/ui/BatteryStrip.qml tests/preview.qml tests/qt/test.qml
git diff --check
```

Без `.runtime` пропускается тест настоящего декодера Solaar. Тесты планировщика используют искусственные показания. Тест интеграции Qt собирает плагин во временном каталоге и проверяет обмен с тестовым процессом без графического сеанса и доступа к USB. Для визуальной проверки используйте `tests/preview.qml` с Qt Quick 5. В нём показаны четыре комбинации зарядки и вертикальная панель.

## Сборка пакета

```sh
sha256sum --check RUNTIME-SHA256.txt
/usr/bin/python3 install.py --build
```

Сборка создаёт `dist/peripheral-battery-widget-0.2.0.plasmoid` без изменения установленной версии. В комплекте есть `metadata.json`, `contents/ui`, скрипты с зависимостями и `contents/native` с плагином Qt 5.15. Для компиляции используются `moc`, `pkg-config` и `g++`. Собранную библиотеку не нужно добавлять в Git. См. также [проверку и выпуск архивов](RELEASING.md).

Для проверки на оборудовании установите пакет [по инструкции](INSTALLATION.md) и откройте отдельное окно.

```sh
plasmawindowed local.peripheral.battery
```

Проверьте появление показаний по отдельности, обновление по нажатию, раздельные отметки времени в подсказке и исчезновение соответствующего процесса после закрытия окна. Дополнительный экземпляр на панели продолжит работать.

## Замеры

Запускайте проверки по очереди. Если другие программы одновременно опрашивают приёмники, время отклика может меняться.

```sh
/usr/bin/python3 tools/benchmark.py --mode once
/usr/bin/python3 tools/benchmark.py --mode watch --seconds 150
```

Параметр `--script /path/to/battery.py` позволяет проверить другую копию. Режим `once` измеряет один запуск со всеми дочерними процессами и пересчитывает нагрузку на минуту. `watch` измеряет всё окно и дополнительно показывает интервал после 10 секунд прогрева. Счётчик ответов определяется по индивидуальным отметкам времени. Подробности и результаты приведены в [VALIDATION.md](VALIDATION.md).

Сохраняйте ID `local.peripheral.battery`. При изменении формата сообщений проверяйте обе стороны обмена. При добавлении устройств указывайте USB ID и проверяйте протокол на оборудовании. Настройки DPI, EQ и сопряжение в путь чтения заряда не входят.
