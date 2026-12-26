"""Keep test collection and the FastAPI lifespan away from the installed library."""
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from backend.app import logging_config


def pytest_configure(config):
    # Test modules import main during collection, before even session fixtures run.
    temporary = TemporaryDirectory(prefix="companion-tests-")
    config.add_cleanup(temporary.cleanup)
    patch = pytest.MonkeyPatch()
    config.add_cleanup(patch.undo)
    root = Path(temporary.name)
    patch.setenv("DATA_DIR", str(root / "data"))
    patch.setenv("DATABASE_PATH", str(root / "data/companion.sqlite3"))
    patch.setenv("LOG_DIR", str(root / "data/logs"))
    patch.setenv("PLAYWRIGHT_BROWSERS_PATH", str(root / "browsers"))
    patch.setenv("VDJ_HOME", str(root / "VirtualDJ"))
    # Keep pytest's own handlers and avoid an open file handle during cleanup.
    patch.setattr(logging_config, "configure_logging", lambda _: logging_config.LiveLogHandler())
