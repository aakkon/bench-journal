from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path


DEFAULT_TEST_CODES = (
    # Public sample categories only. Replace with your own codes through project-specific config if needed.
    "TEST-A",
    "TEST-B",
    "TEST-C",
)

TEST_CODE_ALIASES = {
    "TESTA": "TEST-A",
    "TESTB": "TEST-B",
    "TESTC": "TEST-C",
}

# Generic event classification rules.
# Keep this public-safe: use generic patterns, not company-specific messages.
EVENT_PATTERNS = {
    "CYCLE": ("[monitoring:cycle]", "cycle"),
    "ERROR": ("application in error", " error", "error on", ";error;", "[error]", "alarm", "critical"),
    "SMARTSTOP": ("smartstop mode entered", "stopped by smartstop"),
    "START": ("automatic mode entered", "test started", "sequence started"),
    "STOP": ("test finished", "sequence finished", "exit from smartstop mode"),
    "MONITORING": ("monitoring",),
}

# Lines that are noisy for the report. Important events such as errors and stops
# are intentionally kept and classified instead of being discarded.
IGNORED_LINE_PATTERNS = (
    "versioning",
    "application ready",
    "sequence table is now starting",
)

@dataclass(frozen=True)
class AppConfig:
    smb_user: str = field(default_factory=lambda: os.getenv("SMB_USER", ""))
    smb_password: str = field(default_factory=lambda: os.getenv("SMB_PASS", ""))
    smb_share: str = field(default_factory=lambda: os.getenv("BENCH_JOURNAL_SMB_SHARE", "example_share"))
    smb_folder: str = field(default_factory=lambda: os.getenv("BENCH_JOURNAL_SMB_FOLDER", "example_folder"))
    base_output_dir: Path = field(default_factory=lambda: Path(os.getenv("BENCH_JOURNAL_OUTPUT_DIR", Path.home() / "Desktop" / "BenchJournal")))
    final_processed_dir: Path | None = field(default_factory=lambda: _optional_path("BENCH_JOURNAL_FINAL_PROCESSED_DIR"))
    final_master_dir: Path | None = field(default_factory=lambda: _optional_path("BENCH_JOURNAL_FINAL_MASTER_DIR"))
    max_workers: int = field(default_factory=lambda: _int_env("BENCH_JOURNAL_MAX_WORKERS", 8))
    connection_timeout_seconds: int = field(default_factory=lambda: _int_env("BENCH_JOURNAL_CONNECT_TIMEOUT", 6))
    days_to_collect: int = field(default_factory=lambda: _int_env("BENCH_JOURNAL_DAYS_TO_COLLECT", 2))
    allowed_tests: tuple[str, ...] = field(default_factory=lambda: tuple(_csv_env("BENCH_JOURNAL_ALLOWED_TESTS", "")))
    target_ips: tuple[str, ...] = field(default_factory=lambda: tuple(_target_ips_from_env()))
    dry_run: bool = field(default_factory=lambda: _bool_env("BENCH_JOURNAL_DRY_RUN", False))

    def valid_log_dates(self) -> set[date]:
        today = date.today()
        return {today.fromordinal(today.toordinal() - offset) for offset in range(self.days_to_collect)}


def _optional_path(env_name: str) -> Path | None:
    value = os.getenv(env_name, "").strip()
    return Path(value) if value else None


def _csv_env(env_name: str, default: str) -> list[str]:
    value = os.getenv(env_name, default)
    return [item.strip() for item in value.split(",") if item.strip()]


def _int_env(env_name: str, default: int) -> int:
    value = os.getenv(env_name, str(default)).strip()
    try:
        return int(value)
    except ValueError:
        return default


def _bool_env(env_name: str, default: bool) -> bool:
    value = os.getenv(env_name, str(default)).strip().lower()
    return value in {"1", "true", "yes", "y", "on"}


def _target_ips_from_env() -> list[str]:
    explicit = _csv_env("BENCH_JOURNAL_TARGET_IPS", "")
    if explicit:
        return explicit

    # Safe documentation examples. Replace with real targets via BENCH_JOURNAL_TARGET_IPS.
    # Example private lab addresses only; no company network values are stored here.
    return ["10.0.0.10", "10.0.0.11"]
