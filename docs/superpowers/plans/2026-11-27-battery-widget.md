# Battery Widget Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Рабочая первая версия виджета заряда с 🖱 и 🎧 для KDE Latte Dock.
**Architecture:** QML-плазмоид вызывает Python, который опрашивает две модели через отдельные процессы Solaar и возвращает JSON. Без фонового сервиса и записи параметров устройств.
**Tech Stack:** Plasma 5, QtQuick 2 / Qt 5.15, Python 3.12, Solaar 1.1.20.
**Spec:** docs/superpowers/specs/2026-11-27-battery-widget-design.md

## Global Constraints

Иконки 🖱 и 🎧, порядок мышь/наушники, обновление 60 секунд, порог 20%, неизвестный заряд «—». Пользовательские настройки устройства не менять. Работать в текущем новом проекте без отдельного worktree. Продолжать реализацию в этом чате по прямому поручению пользователя.

## Review Focus

- 0% не должен становиться неизвестным зарядом.
- Нет связи/ошибка/timeout не должны сохранять старые проценты.
- USB и приёмник мыши не должны давать дубликаты.
- Ошибка одного устройства не должна скрывать второе.
- Короткие обновления не должны порождать параллельные запросы к одному hidraw.

## Task 1: Backend

Files: package/contents/scripts/battery.py, tests/test_battery.py.
Interface: JSON {version, updated_at, devices:[{id,name,icon,percentage,status,error}]}.
- [x] Write tests for validation of levels, zero, unknown status and subprocess failure/timeout isolation; run RED.
- [x] Implement snapshot(), probe(kind), and a CLI emitting JSON; query USB IDs dynamically, read battery without configuration helpers.
- [x] Run unittest suite GREEN and actual hardware query; compare with previous successful reading.

## Task 2: QML and installation

Files: package/metadata.json, package/contents/ui/{main.qml,BatteryStrip.qml,Status.js}, tests/test-status.js, install.py, README.md.
Interface: backend JSON -> QML status text, tooltip and colors. Timeout/malformed output replaces previous snapshot with unknown values.
- [x] Write JS tests for charging, unknown/disconnected/low values and stale/malformed data; run RED.
- [x] Implement compact widget for horizontal/vertical panels, asynchronous executable source and single-query guard.
- [x] Write local installer preserving runtime licenses and instructions; install package with kpackagetool5.
- [x] Run full tests and plasmawindowed; inspect widget rendering and application errors.
- [x] Independent code review, fix material findings, package local deliverable and report verified scope.

## Фактические уточнения

В системе нет QML QtTest и PyQt5.QtQml. Чистая JS-логика проверяется Node.js, QML — qmllint и настоящим plasmawindowed. Это не требует изменения системных пакетов. Итоговая проверка и ограничения: docs/VALIDATION.md.
