from __future__ import annotations

import logging
import os
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

from .config import AppConfig
from .discovery import Target

logger = logging.getLogger("bench_journal")


def collect_logs(target: Target, destination: Path, config: AppConfig) -> int:
    """Copy recent .log/.txt files from one SMB target into destination."""
    logger.info("[INFO] Checking %s", target.unc_folder)
    destination.mkdir(parents=True, exist_ok=True)

    if config.dry_run:
        logger.info("[DRY-RUN] Would scan recent .log/.txt files in %s", target.unc_folder)
        return 0

    try:
        filenames = os.listdir(target.unc_folder)
    except Exception as exc:
        logger.error("[ERROR] Cannot access %s: %s", target.unc_folder, exc)
        return 0

    copied = 0
    valid_dates = config.valid_log_dates()

    for filename in filenames:
        if not filename.lower().endswith((".log", ".txt")):
            continue

        source = Path(target.unc_folder) / filename
        try:
            modified_date = datetime.fromtimestamp(source.stat().st_mtime).date()
        except Exception as exc:
            logger.warning("[WARN] Cannot read timestamp for %s: %s", source, exc)
            continue

        if modified_date not in valid_dates:
            continue

        target_name = f"{target.ip.replace('.', '_')}_{filename}"
        output = destination / target_name

        try:
            shutil.copy2(source, output)
            copied += 1
            logger.info("[OK] Copied %s from %s", filename, target.ip)
        except Exception as exc:
            logger.error("[ERROR] Could not copy %s: %s", source, exc)

    return copied


def collect_logs_parallel(targets: list[Target], destination: Path, config: AppConfig) -> int:
    """Collect logs from all targets using a small worker pool."""
    total = 0
    with ThreadPoolExecutor(max_workers=config.max_workers) as executor:
        futures = {executor.submit(collect_logs, target, destination, config): target for target in targets}
        for future in as_completed(futures):
            target = futures[future]
            try:
                count = future.result()
            except Exception as exc:
                logger.exception("[ERROR] Unexpected error in %s: %s", target.ip, exc)
                continue
            total += count
            logger.info("[SUMMARY] %s: %s files copied", target.ip, count)
    return total
