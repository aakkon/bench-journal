from __future__ import annotations

import logging
import subprocess
from dataclasses import dataclass

from .config import AppConfig

logger = logging.getLogger("bench_journal")


@dataclass(frozen=True)
class Target:
    ip: str
    share: str
    folder: str

    @property
    def unc_share(self) -> str:
        return f"\\\\{self.ip}\\{self.share}"

    @property
    def unc_folder(self) -> str:
        return f"{self.unc_share}\\{self.folder}"


def discover_targets(config: AppConfig) -> list[Target]:
    """Connect to configured SMB shares and return reachable targets."""
    targets: list[Target] = []

    for ip in config.target_ips:
        target = Target(ip=ip, share=config.smb_share, folder=config.smb_folder)

        if config.dry_run:
            logger.info("[DRY-RUN] Would connect to %s", target.unc_share)
            targets.append(target)
            continue

        if not config.smb_user or not config.smb_password:
            raise RuntimeError("Missing SMB_USER or SMB_PASS environment variable.")

        command = f'net use {target.unc_share} /user:{config.smb_user} {config.smb_password}'

        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=config.connection_timeout_seconds,
            )
        except subprocess.TimeoutExpired:
            logger.warning("[TIMEOUT] %s did not respond in time", ip)
            continue

        stderr = (result.stderr or "").lower()
        if result.returncode == 0 or "ya está conectado" in stderr or "already connected" in stderr:
            logger.info("[OK] Connected to %s", target.unc_share)
            targets.append(target)
        else:
            logger.error("[ERROR] Could not connect to %s: %s", target.unc_share, result.stderr.strip())

    return targets
