import argparse
import ast
from dataclasses import dataclass, field
from pathlib import Path

# Папки, содержимое которых не нужно анализировать.
IGNORED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "reports",
}


@dataclass(frozen=True)
class Issue:
    """Одна найденная проблема в исходном коде."""

    path: str
    line: int
    code: str
    severity: str
    message: str


@dataclass
class AnalysisResult:
    """Общие результаты анализа проекта."""

    files_scanned: int = 0
    lines_scanned: int = 0
    functions_found: int = 0
    classes_found: int = 0
    issues: list[Issue] = field(default_factory=list)


def discover_python_files(root: str | Path) -> list[Path]:
    """Находит Python-файлы в проекте."""

    root_path = Path(root).expanduser()

    if not root_path.exists():
        raise FileNotFoundError(
            f"Directory does not exist: {root_path}"
        )

    if not root_path.is_dir():
        raise NotADirectoryError(
            f"Path is not a directory: {root_path}"
        )

    root_path = root_path.resolve()
    python_files = []

    for path in root_path.rglob("*.py"):
        relative_path = path.relative_to(root_path)

        # Пропускаем файлы из служебных папок.
        if any(
            part in IGNORED_DIRS
            for part in relative_path.parts[:-1]
        ):
            continue

        python_files.append(path)

    # Сортируем, чтобы результат всегда был предсказуемым.
    return sorted(python_files, key=lambda path: path.as_posix())


def analyze_project(root: str | Path) -> AnalysisResult:
    """Анализирует Python-файлы проекта и собирает статистику."""

    root_path = Path(root).expanduser().resolve()
    python_files = discover_python_files(root_path)

    result = AnalysisResult()

    for file_path in python_files:
        result.files_scanned += 1

        try:
            source = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            result.issues.append(
                Issue(
                    path=file_path.relative_to(root_path).as_posix(),
                    line=1,
                    code="FILE_READ_ERROR",
                    severity="error",
                    message=f"Could not read file: {error}",
                )
            )
            continue

        result.lines_scanned += len(source.splitlines())

        try:
            tree = ast.parse(source, filename=str(file_path))
        except SyntaxError as error:
            result.issues.append(
                Issue(
                    path=file_path.relative_to(root_path).as_posix(),
                    line=error.lineno or 1,
                    code="SYNTAX_ERROR",
                    severity="error",
                    message=error.msg,
                )
            )
            continue

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                result.functions_found += 1

            elif isinstance(node, ast.ClassDef):
                result.classes_found += 1

            if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id in {"eval", "exec"}
            ):
                result.issues.append(
                    Issue(
                        path=file_path.relative_to(root_path).as_posix(),
                        line=node.lineno,
                        code="DYNAMIC_EXECUTION",
                        severity="warning",
                        message=f"Calling {node.func.id}() executes dynamic code",
                    )
                )

            if isinstance(node, ast.ExceptHandler) and node.type is None:
                result.issues.append(
                    Issue(
                        path=file_path.relative_to(root_path).as_posix(),
                        line=node.lineno,
                        code="BARE_EXCEPT",
                        severity="warning",
                        message="Bare except catches all exceptions",
                    )
                )
    return result


def render_report(result: AnalysisResult) -> str:
    """Создаёт текст Markdown-отчёта."""

    lines = [
        "# Code Inspector Report",
        "",
        "## Summary",
        "",
        f"- Python files scanned: {result.files_scanned}",
        f"- Lines scanned: {result.lines_scanned}",
        f"- Functions found: {result.functions_found}",
        f"- Classes found: {result.classes_found}",
        f"- Issues found: {len(result.issues)}",
        "",
        "## Findings",
        "",
    ]

    if result.issues:
        lines.append("| File | Line | Code | Severity | Message |")
        lines.append("|---|---:|---|---|---|")

        for issue in result.issues:
            message = issue.message.replace("|", "\\|")
            lines.append(
                f"| {issue.path} | {issue.line} | "
                f"{issue.code} | {issue.severity} | {message} |"
            )
    else:
        lines.append("No issues found.")

    return "\n".join(lines) + "\n"


def write_report(
    result: AnalysisResult,
    output_path: str | Path,
) -> Path:
    """Сохраняет отчёт в Markdown-файл."""

    report_path = Path(output_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(render_report(result), encoding="utf-8")

    return report_path


def main() -> int:
    """Запускает Code Inspector из командной строки."""

    parser = argparse.ArgumentParser(
        description="Analyze Python source code."
    )
    parser.add_argument(
        "root",
        nargs="?",
        default=".",
        help="Project directory to analyze",
    )
    parser.add_argument(
        "--output",
        default="reports/report.md",
        help="Path to the Markdown report",
    )

    args = parser.parse_args()

    result = analyze_project(args.root)
    report_path = write_report(result, args.output)

    print(f"Files scanned: {result.files_scanned}")
    print(f"Issues found: {len(result.issues)}")
    print(f"Report written: {report_path}")

    if any(issue.severity == "error" for issue in result.issues):
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

