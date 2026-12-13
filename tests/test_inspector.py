
import pytest

from src.inspector import (
    AnalysisResult,
    Issue,
    analyze_project,
    discover_python_files,
    write_report,
)


def test_discover_python_files_returns_sorted_files(tmp_path):
    """Находит Python-файлы и сортирует их по имени."""

    source_dir = tmp_path / "src"
    source_dir.mkdir()

    (source_dir / "zebra.py").write_text("", encoding="utf-8")
    (source_dir / "alpha.py").write_text("", encoding="utf-8")
    (source_dir / "notes.txt").write_text("text", encoding="utf-8")

    result = discover_python_files(tmp_path)

    relative_paths = [
        path.relative_to(tmp_path).as_posix()
        for path in result
    ]

    assert relative_paths == [
        "src/alpha.py",
        "src/zebra.py",
    ]


def test_discover_python_files_ignores_service_directories(tmp_path):
    """Не анализирует виртуальное окружение и кэш."""

    (tmp_path / "src").mkdir()
    (tmp_path / ".venv" / "Lib").mkdir(parents=True)
    (tmp_path / "src" / "__pycache__").mkdir()

    (tmp_path / "src" / "main.py").write_text("", encoding="utf-8")
    (tmp_path / ".venv" / "Lib" / "ignored.py").write_text("", encoding="utf-8")
    (tmp_path / "src" / "__pycache__" / "cached.py").write_text("", encoding="utf-8")

    result = discover_python_files(tmp_path)

    assert len(result) == 1
    assert result[0].name == "main.py"


def test_discover_python_files_raises_for_missing_directory(tmp_path):
    """Сообщает об ошибке, если папка не существует."""

    missing_dir = tmp_path / "missing"

    with pytest.raises(FileNotFoundError):
        discover_python_files(missing_dir)


def test_discover_python_files_raises_for_file(tmp_path):
    """Сообщает об ошибке, если вместо папки передан файл."""

    file_path = tmp_path / "example.py"
    file_path.write_text("", encoding="utf-8")

    with pytest.raises(NotADirectoryError):
        discover_python_files(file_path)


def test_analysis_results_have_independent_issue_lists():
    """Результаты разных анализов не разделяют список проблем."""

    first = AnalysisResult()
    second = AnalysisResult()

    first.issues.append(
        Issue(
            path="example.py",
            line=5,
            code="EVAL_CALL",
            severity="warning",
            message="Use of eval() may be unsafe",
        )
    )

    assert len(first.issues) == 1
    assert len(second.issues) == 0

def test_analyze_project_counts_files_lines_functions_and_classes(tmp_path):
    """Подсчитывает основные элементы Python-проекта."""

    source = (
        "class Greeter:\n"
        "    def greet(self):\n"
        "        return 'hello'\n"
        "\n"
        "async def load():\n"
        "    return None\n"
    )

    (tmp_path / "main.py").write_text(source, encoding="utf-8")

    result = analyze_project(tmp_path)

    assert result.files_scanned == 1
    assert result.lines_scanned == 6
    assert result.functions_found == 2
    assert result.classes_found == 1
    assert result.issues == []


def test_analyze_project_detects_syntax_errors(tmp_path):
    """Обнаруживает файлы с синтаксическими ошибками."""

    source = "def broken(:\n    pass\n"
    (tmp_path / "broken.py").write_text(source, encoding="utf-8")

    result = analyze_project(tmp_path)

    assert result.files_scanned == 1
    assert len(result.issues) == 1
    assert result.issues[0].code == "SYNTAX_ERROR"
    assert result.issues[0].severity == "error"
    assert result.issues[0].line == 1


def test_analyze_project_handles_empty_project(tmp_path):
    """Корректно обрабатывает проект без Python-файлов."""

    result = analyze_project(tmp_path)

    assert result.files_scanned == 0
    assert result.lines_scanned == 0
    assert result.functions_found == 0
    assert result.classes_found == 0
    assert result.issues == []


def test_detects_dynamic_execution(tmp_path):
    """Находит вызовы eval и exec."""

    source = "value = eval('2 + 2')\nexec('print(1)')\n"
    (tmp_path / "example.py").write_text(source, encoding="utf-8")

    result = analyze_project(tmp_path)

    assert len(result.issues) == 2
    assert {issue.code for issue in result.issues} == {
        "DYNAMIC_EXECUTION"
    }


def test_detects_bare_except(tmp_path):
    """Находит обработчики except без типа исключения."""

    source = (
        "try:\n"
        "    work()\n"
        "except:\n"
        "    pass\n"
    )
    (tmp_path / "example.py").write_text(source, encoding="utf-8")

    result = analyze_project(tmp_path)

    assert len(result.issues) == 1
    assert result.issues[0].code == "BARE_EXCEPT"
    assert result.issues[0].severity == "warning"


def test_write_report_creates_markdown_file(tmp_path):
    """Создаёт Markdown-отчёт с результатами анализа."""

    result = AnalysisResult(
        files_scanned=2,
        lines_scanned=20,
        functions_found=3,
        classes_found=1,
    )

    result.issues.append(
        Issue(
            path="example.py",
            line=4,
            code="BARE_EXCEPT",
            severity="warning",
            message="Bare except catches all exceptions",
        )
    )

    output = tmp_path / "reports" / "report.md"
    report_path = write_report(result, output)

    content = report_path.read_text(encoding="utf-8")

    assert report_path.exists()
    assert "# Code Inspector Report" in content
    assert "Python files scanned: 2" in content
    assert "Functions found: 3" in content
    assert "BARE_EXCEPT" in content
