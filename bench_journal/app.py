from __future__ import annotations

import logging
import shutil
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from .collector import collect_logs_parallel
from .config import AppConfig
from .discovery import discover_targets
from .logging_utils import configure_logging
from .report import copy_directory_contents, process_log_directory

logger = logging.getLogger("bench_journal")


def run(config: AppConfig | None = None, *, dry_run: bool | None = None) -> None:
    config = config or AppConfig()
    if dry_run is not None:
        config = replace(config, dry_run=dry_run)

    run_id = datetime.now().strftime("%y%m%d_%H-%M-%S")
    run_dir = config.base_output_dir / f"Logs_{run_id}"
    source_dir = run_dir / "Logs_Source"
    processed_dir = run_dir / f"Logs_{run_id}"
    log_file = run_dir / "bench_journal_run.log"

    source_dir.mkdir(parents=True, exist_ok=True)
    configure_logging(log_file)

    logger.info("[INFO] Run folder: %s", run_dir)
    logger.info("[INFO] Source logs: %s", source_dir)
    logger.info("[INFO] Dry-run: %s", config.dry_run)
    logger.info("[INFO] Allowed tests: %s", ", ".join(config.allowed_tests) if config.allowed_tests else "all")

    targets = discover_targets(config)
    if not targets:
        logger.warning("[WARN] No reachable targets found")
        return

    copied = collect_logs_parallel(targets, source_dir, config)
    logger.info("[SUMMARY] Total copied files: %s", copied)

    if config.dry_run:
        logger.info("[DRY-RUN] Stop before parsing because files were not copied")
        return

    master_report = process_log_directory(
        input_dir=source_dir,
        output_dir=processed_dir,
        allowed_tests=config.allowed_tests,
        run_id=run_id,
    )

    if config.final_processed_dir:
        final_processed = config.final_processed_dir / f"Logs_{run_id}"
        copy_directory_contents(processed_dir, final_processed, dry_run=config.dry_run)
        logger.info("[OK] Processed files copied to: %s", final_processed)

    if master_report and config.final_master_dir:
        if config.dry_run:
            logger.info("[DRY-RUN] Would copy master report to: %s", config.final_master_dir)
        else:
            config.final_master_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(master_report, config.final_master_dir / master_report.name)
            logger.info("[OK] Master report copied to: %s", config.final_master_dir)
