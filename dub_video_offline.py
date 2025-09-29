import argparse
import os
import sys
import time
import shutil
from pathlib import Path

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.progress import Progress, SpinnerColumn, TextColumn
except Exception:
    # Fallback if rich is not installed yet; minimal console
    Console = None


def print_console(message: str) -> None:
    if Console is None:
        print(message)
    else:
        Console().print(message)


def validate_paths(input_path: Path, output_path: Path, glossary_path: Path) -> None:
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    if not input_path.is_file():
        raise FileNotFoundError(f"Input is not a file: {input_path}")
    if glossary_path and not glossary_path.exists():
        raise FileNotFoundError(f"Glossary not found: {glossary_path}")
    output_dir = output_path.parent
    output_dir.mkdir(parents=True, exist_ok=True)


def simulate_pipeline(dry_run: bool) -> None:
    steps = [
        "Transcribing audio (ASR)",
        "Translating transcript",
        "Generating dubbed speech",
        "Muxing audio and video",
    ]
    if Console is None:
        for step in steps:
            print(f"- {step}...")
            time.sleep(0.2 if dry_run else 0.6)
        return
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        transient=True,
    ) as progress:
        for step in steps:
            task_id = progress.add_task(step, total=None)
            time.sleep(0.2 if dry_run else 0.6)
            progress.remove_task(task_id)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline video dubbing pipeline")
    parser.add_argument("--input", required=True, help="Path to input video file")
    parser.add_argument("--output", required=True, help="Path to output dubbed video file")
    parser.add_argument("--glossary", required=False, default="", help="Path to glossary terms file")
    parser.add_argument("--model", required=False, default="medium", help="ASR/TTS model preset")
    parser.add_argument("--dry-run", action="store_true", help="Simulate pipeline without heavy processing")
    args = parser.parse_args(argv)

    input_path = Path(args.input)
    output_path = Path(args.output)
    glossary_path = Path(args.glossary) if args.glossary else Path()

    # Prepare log file
    project_root = Path(__file__).resolve().parent
    logs_dir = project_root / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / f"pipeline-{int(time.time())}.log"

    def log_line(text: str) -> None:
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        with log_file.open("a", encoding="utf-8") as fh:
            fh.write(f"[{timestamp}] {text}\n")

    try:
        validate_paths(input_path, output_path, glossary_path)
    except Exception as exc:
        print_console(f"[red]Validation failed:[/red] {exc}")
        log_line(f"ERROR Validation failed: {exc}")
        return 2

    start_time = time.perf_counter()
    log_line(f"START input={input_path} output={output_path} model={args.model} dry_run={args.dry_run}")

    if Console:
        console = Console()
        table = Table(title="Dub Video Offline - Run Config")
        table.add_column("Key")
        table.add_column("Value")
        table.add_row("Input", str(input_path))
        table.add_row("Output", str(output_path))
        table.add_row("Glossary", str(glossary_path) if glossary_path else "(none)")
        table.add_row("Model", str(args.model))
        table.add_row("Dry Run", str(bool(args.dry_run)))
        table.add_row("CWD", os.getcwd())
        console.print(Panel.fit(table))
    else:
        print(
            f"Config:\n  input={input_path}\n  output={output_path}\n  glossary={glossary_path or '(none)'}\n  model={args.model}\n  dry_run={args.dry_run}"
        )

    try:
        simulate_pipeline(dry_run=args.dry_run)
        if args.dry_run:
            output_path.write_bytes(b"DEBUG-PLACEHOLDER")
            log_line("DRY_RUN wrote placeholder output")
        else:
            shutil.copyfile(input_path, output_path)
            log_line(f"COPIED input to output {output_path}")
        elapsed = time.perf_counter() - start_time
        log_line(f"DONE elapsed={elapsed:.2f}s")
        return 0
    except KeyboardInterrupt:
        print_console("[yellow]Aborted by user[/yellow]")
        log_line("ABORT user interrupt")
        return 130
    except Exception as exc:
        print_console(f"[red]Processing failed:[/red] {exc}")
        log_line(f"ERROR {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())


