# Публикация репозитория и релиза

[← README](../README.md)

Эти действия выполняет владелец репозитория. Команды публикации приведены как инструкция; сама подготовка документации ничего не загружает на GitHub.

## 1. Подготовить репозиторий

Рекомендуемое имя: `peripheral-battery-widget`.

Описание для поля About:

> KDE Plasma 5 / Latte Dock widget for Logitech G502 X LIGHTSPEED and PRO X 2 battery status.

Темы (Topics): `kde`, `plasma5`, `latte-dock`, `qml`, `python`, `logitech`, `battery-monitor`.

README, CONTRIBUTING, LICENSE и CHANGELOG находятся в корне. Шаблоны issues и pull request находятся в `.github`. Ссылки внутри документации относительные и не зависят от имени владельца. GitHub автоматически показывает корневой README и распознаёт CONTRIBUTING: [README](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes), [правила участия](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/setting-guidelines-for-repository-contributors).

Перед отправкой:

```sh
git status --short
git diff --check
git ls-files .runtime dist
```

Последняя команда не должна выводить файлы: runtime и результаты сборки не входят в Git. Убедитесь, что публикуете только нужные исходники, документы и скриншоты. Если меняете имя проекта, сохраните внутренний ID виджета для совместимости существующих установок.

## 2. Загрузить исходники

Создайте на GitHub пустой репозиторий без автоматически сгенерированных README/LICENSE, поскольку они уже есть в проекте. Замените `OWNER` и `REPOSITORY` на ваши значения.

```sh
git remote -v
# Выполните следующую строку, только если origin ещё не настроен:
git remote add origin https://github.com/OWNER/REPOSITORY.git
git push -u origin main
```

Перед push изменения должны быть сохранены в локальных коммитах. Для существующего `origin` сначала проверьте его адрес; не добавляйте второй и не используйте force push.

## 3. Проверить релиз

- Согласуйте версию `package/metadata.json`, CHANGELOG и команд установки в документации.
- Выполните все проверки из [DEVELOPMENT.md](DEVELOPMENT.md), включая аппаратный запрос и подсказку.
- Проверьте `sha256sum --check RUNTIME-SHA256.txt`.
- Сохраните лицензии и исходники зависимостей в полном архиве.
- В заметках укажите проверенную ОС/Python/архитектуру, недоступность Plasma 6 и непроверенные аппаратные сценарии.

Сборка `.plasmoid` описана в [DEVELOPMENT.md](DEVELOPMENT.md). Он удобен для установки; полный архив ниже нужен также для получения исходников и runtime.

## 4. Собрать полный архив

Выполняйте из корня проекта **после добавления всех нужных файлов в Git**. Рецепт берёт отслеживаемые файлы и точный список runtime из манифеста. Кэши, `.git`, личные настройки и результаты предыдущих сборок не включаются.

```sh
python3 - <<'PY'
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile

root = Path.cwd()
version = json.loads((root / 'package/metadata.json').read_text())['KPlugin']['Version']
tracked = subprocess.check_output(['git', 'ls-files', '-z']).decode().split('\0')
files = [Path(name) for name in tracked if name]
for line in (root / 'RUNTIME-SHA256.txt').read_text().splitlines():
    digest, name = line.split('  ', 1)
    path = root / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise SystemExit(f'Runtime checksum mismatch: {name}')
    files.append(Path(name))
out = root / 'dist'
out.mkdir(exist_ok=True)
archive = out / f'peripheral-battery-widget-local-{version}.tar.gz'
with tarfile.open(archive, 'w:gz') as tf:
    for relative in sorted(set(files)):
        tf.add(root / relative, arcname=str(Path('peripheral-battery-widget') / relative), recursive=False)
assets = sorted(out.glob(f'*{version}*.plasmoid')) + [archive]
(out / 'SHA256SUMS').write_text(''.join(
    f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n' for p in assets))
print(archive)
print(out / 'SHA256SUMS')
PY
```

Если сначала собрать `.plasmoid`, его контрольная сумма тоже попадёт в `SHA256SUMS`. В остальных случаях манифест содержит только полный архив. Проверяйте файл из папки с перечисленными файлами:

```sh
cd dist
sha256sum --check SHA256SUMS
cd ..
```

Распакуйте архив в новую папку и проверьте установку из него. Это проверка переносимости комплекта, а не независимая сборка Solaar из upstream-исходников: ограничение описано в [THIRD_PARTY.md](../THIRD_PARTY.md).

## 5. Создать GitHub Release

Создайте тег на проверенном коммите:

```sh
git tag -a v0.2.0 -m 'Peripheral Battery Widget 0.2.0'
git push origin v0.2.0
```

В GitHub откройте Releases → Draft a new release, выберите тег и приложите:

- `peripheral-battery-widget-local-0.2.0.tar.gz`;
- `peripheral-battery-widget-0.2.0.plasmoid`, если собран;
- `SHA256SUMS`.

В описание перенесите соответствующий раздел CHANGELOG и ограничения совместимости. До публичного выпуска проверьте draft и скачивание приложенных файлов. GitHub автоматически создаёт отдельные архивы исходников по тегу; они **не заменяют** полный файл с `.runtime`. Подробнее: [документация GitHub Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository).

Публикуйте 0.2.x как предварительную версию (pre-release), пока остаются обозначенные ограничения проверки оборудования и происхождения runtime. Не заявляйте поддержку других версий Python, Plasma или устройств без проверки.
