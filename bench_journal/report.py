from __future__ import annotations

import logging
import shutil
from datetime import datetime
from pathlib import Path

import pandas as pd
from openpyxl.styles import Font

from .parser import ParsedLog, event_rows, parse_log_file

logger = logging.getLogger("bench_journal")


def process_log_directory(input_dir: Path, output_dir: Path, allowed_tests: tuple[str, ...], run_id: str) -> Path | None:
    """Parse logs from input_dir and generate individual + master Excel reports."""
    output_dir.mkdir(parents=True, exist_ok=True)

    parsed_logs: list[ParsedLog] = []
    all_events: list[dict] = []

    for path in sorted(input_dir.iterdir()):
        if not path.is_file() or path.suffix.lower() not in {".log", ".txt"}:
            continue

        parsed = parse_log_file(path)
        if parsed is None:
            continue

        if allowed_tests and parsed.test not in allowed_tests:
            logger.info("[SKIP] %s ignored because test '%s' is not allowed", path.name, parsed.test)
            continue

        parsed_logs.append(parsed)
        all_events.extend(event_rows(parsed))
        _write_individual_report(parsed, output_dir)

    if not parsed_logs:
        logger.info("[INFO] No matching log files found")
        return None

    master_path = output_dir / f"MasterBenchJournal_{run_id}.xlsx"
    _write_master_report(parsed_logs, all_events, master_path, input_dir)
    logger.info("[OK] Master report created: %s", master_path)
    return master_path


def copy_directory_contents(source: Path, destination: Path, dry_run: bool = False) -> None:
    if dry_run:
        logger.info("[DRY-RUN] Would copy directory contents %s -> %s", source, destination)
        return

    destination.mkdir(parents=True, exist_ok=True)
    for item in source.iterdir():
        output = destination / item.name
        if item.is_file():
            shutil.copy2(item, output)
        elif item.is_dir():
            shutil.copytree(item, output, dirs_exist_ok=True)


def _write_individual_report(parsed: ParsedLog, output_dir: Path) -> None:
    safe_stem = Path(parsed.filename).stem
    output_file = output_dir / f"processed_{safe_stem}.xlsx"

    with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
        export_df = parsed.dataframe.drop(columns=["IsCycle", "IsMonitoring"], errors="ignore")
        export_df.to_excel(writer, index=False, sheet_name="Data")

        worksheet = writer.sheets["Data"]
        bold_font = Font(bold=True)
        for idx, row in parsed.dataframe.iterrows():
            if bool(row.get("IsCycle")):
                for cell in worksheet[idx + 2]:
                    cell.font = bold_font

    logger.info("[OK] Individual report: %s", output_file)


def _write_master_report(parsed_logs: list[ParsedLog], events: list[dict], output_file: Path, source_dir: Path) -> None:
    processed_df = pd.DataFrame(
        [
            {
                "Original File Name": item.filename,
                "Test Bench": item.test_bench,
                "Test": item.test,
                "Last Modification Date": _file_mtime(source_dir / item.filename, "%d.%m.%y"),
                "Last Modification Time": _file_mtime(source_dir / item.filename, "%H:%M:%S"),
                "Number of Monitoring Lines": item.monitoring_lines,
                "Number of Relevant Events": len(item.dataframe),
            }
            for item in parsed_logs
        ]
    )

    with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
        processed_df.to_excel(writer, sheet_name="Processed Files", index=False)

        if events:
            events_df = pd.DataFrame(events)
            events_df.to_excel(writer, sheet_name="All Events", index=False)

            weekly_df = (
                events_df.groupby(["Week of Year", "Test Bench", "Test", "Event Type"])
                .agg(
                    **{
                        "Event Quantity": ("Details", "size"),
                        "Original File Name": ("Original File Name", lambda values: ", ".join(sorted(set(values)))),
                    }
                )
                .reset_index()
            )
            weekly_df = weekly_df[
                ["Week of Year", "Original File Name", "Test Bench", "Test", "Event Type", "Event Quantity"]
            ].sort_values(["Week of Year", "Event Quantity"], ascending=[False, False])
            weekly_df.to_excel(writer, sheet_name="Events per Week", index=False)


def _file_mtime(path: Path, fmt: str) -> str:
    try:
        return datetime.fromtimestamp(path.stat().st_mtime).strftime(fmt)
    except Exception:
        return "N/A"
