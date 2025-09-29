import argparse
import subprocess
import sys
from pathlib import Path

from datetime import datetime
import time

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.traceback import install as rich_traceback_install
except Exception:
    Console = None
    def rich_traceback_install(**_: dict) -> None:  # type: ignore
        return None


def print_console(message: str) -> None:
    if Console is None:
        print(message)
    else:
        Console().print(message)


def find_python_executable(project_root: Path) -> Path:
    candidate = project_root / ".venv" / "Scripts" / "python.exe"
    if candidate.exists():
        return candidate
    return Path(sys.executable)


def main(argv: list[str] | None = None) -> int:
    rich_traceback_install(show_locals=False)

    parser = argparse.ArgumentParser(description="Debug runner for VideoDubbing pipeline")
    parser.add_argument("--input", required=True, help="Path to input video file")
    parser.add_argument("--model", default="medium", help="Model preset")
    parser.add_argument("--dry-run", action="store_true", help="Run the pipeline in dry-run mode")
    args = parser.parse_args(argv)

    project_root = Path(__file__).resolve().parent
    logs_dir = project_root / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now().strftime("%Y%m%d-%H%M%S")
    log_file = logs_dir / f"runner-{run_id}.log"

    def log_line(text: str) -> None:
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        with log_file.open("a", encoding="utf-8") as fh:
            fh.write(f"[{timestamp}] {text}\n")

    incoming_dir = project_root / "incoming"
    output_dir = project_root / "output"
    glossary_file = project_root / "glossary" / "terms.txt"
    script = project_root / "dub_video_offline.py"
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_name = f"debug-{timestamp}.mp4"
    output_path = output_dir / out_name

    if Console:
        console = Console()
        table = Table(title="Debug Run Config")
        for key, value in [
            ("Python", str(find_python_executable(project_root))),
            ("Script", str(script)),
            ("Input", str(Path(args.input).resolve())),
            ("Output", str(output_path)),
            ("Glossary", str(glossary_file)),
            ("Model", args.model),
            ("Dry Run", str(bool(args.dry_run))),
        ]:
            table.add_column("Key") if len(table.columns) == 0 else None
            table.add_column("Value") if len(table.columns) == 1 else None
            table.add_row(key, value)
        console.print(Panel.fit(table))
    else:
        print_console(
            f"python={find_python_executable(project_root)} script={script} input={args.input} output={output_path} dry_run={args.dry_run}"
        )

    python_exe = find_python_executable(project_root)
    cmd = [
        str(python_exe),
        str(script),
        "--input", str(Path(args.input).resolve()),
        "--output", str(output_path),
        "--glossary", str(glossary_file),
        "--model", args.model,
    ]
    if args.dry_run:
        cmd.append("--dry-run")

    start_time = time.perf_counter()
    log_line(f"START cmd={' '.join(cmd)}")
    try:
        process = subprocess.run(cmd, capture_output=True, text=True)
        elapsed = time.perf_counter() - start_time
        if process.stdout:
            log_line("STDOUT BEGIN")
            for line in process.stdout.splitlines():
                log_line(f"> {line}")
            log_line("STDOUT END")
            print_console(f"[green]stdout[/green]\n{process.stdout}")
        if process.stderr:
            log_line("STDERR BEGIN")
            for line in process.stderr.splitlines():
                log_line(f"> {line}")
            log_line("STDERR END")
            print_console(f"[yellow]stderr[/yellow]\n{process.stderr}")
        log_line(f"EXIT code={process.returncode} elapsed={elapsed:.2f}s output={output_path}")
        return process.returncode
    except KeyboardInterrupt:
        log_line("ABORT user interrupt")
        print_console("[yellow]Aborted by user[/yellow]")
        return 130
    except Exception as exc:
        log_line(f"ERROR {exc}")
        print_console(f"[red]Runner failed:[/red] {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())


