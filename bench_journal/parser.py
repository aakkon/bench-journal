from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from .config import DEFAULT_TEST_CODES, EVENT_PATTERNS, IGNORED_LINE_PATTERNS, TEST_CODE_ALIASES

logger = logging.getLogger("bench_journal")



@dataclass(frozen=True)
class ParsedLog:
    filename: str
    test_bench: str
    test: str
    dataframe: pd.DataFrame
    monitoring_lines: int


def extract_test_bench(filename: str) -> str:
    lower_filename = filename.lower()
    positions = [(lower_filename.find(prefix), prefix) for prefix in ("tb-", "tb_")]
    positions = [(index, prefix) for index, prefix in positions if index != -1]

    if not positions:
        return "Unknown"

    start_index, prefix = min(positions, key=lambda item: item[0])
    start = start_index + len(prefix)
    end = lower_filename.find("_", start)
    if end == -1:
        end = lower_filename.find(".", start)
    if end == -1:
        end = len(filename)

    return filename[start:end] or "Unknown"


def extract_test(filename: str) -> str:
    filename_upper = filename.upper()

    for test in DEFAULT_TEST_CODES:
        if test.upper() in filename_upper:
            return test

    for alias, canonical in TEST_CODE_ALIASES.items():
        if alias.upper() in filename_upper:
            return canonical

    return "Unknown Test"


def classify_event(line: str) -> str:
    lower_line = line.lower()
    for event_type, patterns in EVENT_PATTERNS.items():
        if any(pattern.lower() in lower_line for pattern in patterns):
            return event_type
    return "OTHER"


def parse_log_file(path: Path) -> ParsedLog | None:
    """Parse a single log file into a normalized DataFrame."""
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except Exception as exc:
        logger.error("[ERROR] Could not read %s: %s", path, exc)
        return None

    monitoring_lines = sum(1 for line in lines if "monitoring" in line.lower())
    rows: list[dict[str, Any]] = []

    for line in lines:
        if _should_ignore(line):
            continue

        parts = line.split(";")
        if len(parts) < 3:
            continue

        event_type = classify_event(line)
        if event_type == "OTHER":
            continue

        rows.append(
            {
                "Timestamp": parts[0].strip(),
                "Type": parts[1].strip(),
                "Details": ";".join(parts[2:]).strip(),
                "Event Type": event_type,
                "IsCycle": event_type == "CYCLE",
                "IsMonitoring": "monitoring" in line.lower(),
            }
        )

    df = pd.DataFrame(rows)
    if df.empty:
        return None

    filename = path.name
    test_bench = extract_test_bench(filename)
    test = extract_test(filename)
    df["Test Bench"] = test_bench
    df["Test"] = test

    return ParsedLog(
        filename=filename,
        test_bench=test_bench,
        test=test,
        dataframe=df,
        monitoring_lines=monitoring_lines,
    )


def event_rows(parsed: ParsedLog) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for _, row in parsed.dataframe.iterrows():
        timestamp = str(row.get("Timestamp", ""))
        parts = timestamp.split()
        date_text = parts[0] if parts else "N/A"
        time_text = parts[1] if len(parts) > 1 else "N/A"

        try:
            week = datetime.strptime(date_text, "%d.%m.%y").isocalendar()[1]
        except Exception:
            week = "N/A"

        rows.append(
            {
                "Test Bench": parsed.test_bench,
                "Test": parsed.test,
                "Event Type": row.get("Event Type", "OTHER"),
                "Date": date_text,
                "Time": time_text,
                "Week of Year": week,
                "Details": row.get("Details", ""),
                "Original File Name": parsed.filename,
            }
        )

    return rows



def _should_ignore(line: str) -> bool:
    lower_line = line.lower()
    return line.lstrip().startswith("#") or any(pattern.lower() in lower_line for pattern in IGNORED_LINE_PATTERNS)
