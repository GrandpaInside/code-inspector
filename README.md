# Code Inspector

Code Inspector — небольшая программа на Python для статического анализа Python-проектов.

Она помогает быстро проверить структуру проекта, найти некоторые потенциально проблемные конструкции и получить отчёт в формате Markdown.

## Возможности

- Поиск Python-файлов в проекте.
- Пропуск служебных папок и виртуальных окружений.
- Подсчёт файлов, строк, функций и классов.
- Обнаружение синтаксических ошибок.
- Поиск вызовов `eval()` и `exec()`.
- Обнаружение обработчиков `except:` без указания типа исключения.
- Создание Markdown-отчёта.

## Установка

Требуется Python 3.11 или новее.

Создание виртуального окружения:

```bash
python -m venv .venv
```

Активация в Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Установка зависимостей:

```bash
python -m pip install -r requirements-dev.txt
```

## Запуск

Из корневой папки проекта выполни:

```bash
python -m src.inspector . --output reports/report.md
```

Отчёт будет создан в `reports/report.md`.

## Проверка качества

Проверка стиля и импортов:

```bash
python -m ruff check src/inspector.py tests/test_inspector.py
```

Запуск тестов:

```bash
python -m pytest tests/test_inspector.py -v
```

## GitHub Actions

В проекте настроены два независимых процесса.

### Quality CI

Файл: `.github/workflows/01-quality.yml`

Запускается при push, pull request и вручную.

Выполняет две проверки:
- Ruff проверяет стиль кода и импорты.
- Pytest проверяет работу Code Inspector.

### Project CI

Файл: `.github/workflows/02-project.yml`

Запускается при push или вручную.

Выполняет анализ проекта, создаёт Markdown-отчёт и загружает его в GitHub Actions как артефакт `code-inspector-report`.

Результат можно найти во вкладке Actions, открыв успешный запуск Project CI и раздел Artifacts.

## Структура проекта

- `src/inspector.py` — основная логика анализатора.
- `tests/test_inspector.py` — тесты.
- `.github/workflows/01-quality.yml` — Quality CI.
- `.github/workflows/02-project.yml` — Project CI.
- `reports/` — локальные отчёты анализа.

## Используемые технологии

- Python
- AST
- Pytest
- Ruff
- GitHub Actions

Анализатор работает локально и не требует обращения к внешним API или моделям ИИ.
