from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

STARTUP_FILE_NAME = "WifiMouseServer.cmd"


class StartupManager:
    """Manage per-user Windows startup for the packaged desktop app."""

    def __init__(self) -> None:
        self._startup_dir = self._get_startup_dir()

    @property
    def is_supported(self) -> bool:
        return os.name == "nt" and self._startup_dir is not None

    @property
    def startup_file(self) -> Path | None:
        if self._startup_dir is None:
            return None
        return self._startup_dir / STARTUP_FILE_NAME

    def is_enabled(self) -> bool:
        startup_file = self.startup_file
        return startup_file is not None and startup_file.exists()

    def enable(self) -> None:
        if not self.is_supported or self.startup_file is None:
            raise RuntimeError("Startup toggle is only supported on Windows")

        self._startup_dir.mkdir(parents=True, exist_ok=True)
        command = self._startup_command()
        script = (
            "@echo off\n"
            f'start "" {command}\n'
        )
        self.startup_file.write_text(script, encoding="utf-8")
        logger.info("Enabled Windows startup: %s", self.startup_file)

    def disable(self) -> None:
        startup_file = self.startup_file
        if startup_file is None:
            return
        if startup_file.exists():
            startup_file.unlink()
            logger.info("Disabled Windows startup: %s", startup_file)

    def _get_startup_dir(self) -> Path | None:
        if os.name != "nt":
            return None

        appdata = os.getenv("APPDATA")
        if not appdata:
            return None

        return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"

    def _startup_command(self) -> str:
        executable = Path(sys.executable).resolve()
        if getattr(sys, "frozen", False):
            return f'"{executable}" --minimized'

        project_root = Path(__file__).resolve().parents[1]
        app_entry = project_root / "windows_app.py"
        return f'"{executable}" "{app_entry}" --minimized'
