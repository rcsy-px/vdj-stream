"""Manage the optional, installation-local Chromium search fallback."""

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from importlib.resources import files
from pathlib import Path


def chromium_enabled(root: Path) -> bool:
    return not (root / "data/chromium-disabled").is_file()


def set_chromium_enabled(root: Path, enabled: bool) -> None:
    marker = root / "data/chromium-disabled"
    if enabled:
        marker.unlink(missing_ok=True)
    else:
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.touch()


def setup_chromium(root: Path, enabled: bool | None = None) -> None:
    """Run after dependency sync while the backend is stopped, including on updates."""
    root = root.resolve()
    cache = root / "tools/playwright-browsers"
    if enabled is not None:
        set_chromium_enabled(root, enabled)
    if chromium_enabled(root):
        # The provider launches the full browser explicitly, never the headless shell.
        subprocess.run([sys.executable, "-m", "playwright", "install", "--no-shell", "chromium"],
                       env={**os.environ, "PLAYWRIGHT_BROWSERS_PATH": str(cache)}, check=True)
        return
    print("Chromium search fallback disabled. Skipping browser download.")
    # Never use an environment override or follow a redirected cache into another install.
    if not cache.is_dir() or cache.resolve() != cache:
        return
    for build in cache.iterdir():
        if not re.fullmatch(r"chromium(?:_headless_shell)?-[0-9]+", build.name):
            continue
        if build.resolve() != build or not (build / "INSTALLATION_COMPLETE").is_file():
            continue
        try:
            shutil.rmtree(build)
            print(f"Removed Companion's {build.name}.")
        except OSError:
            print(f"Could not remove {build.name}. Close Companion and retry the launcher.")


def chromium_executable(browser_root: Path) -> Path | None:
    manifest = files("playwright").joinpath("driver/package/browsers.json")
    browser = next(item for item in json.loads(manifest.read_text())['browsers']
                   if item['name'] == 'chromium')
    host = 'win64'
    pattern = '*/chrome.exe'
    if sys.platform == 'darwin':
        major = platform.mac_ver()[0].split('.')[0]
        host = f'mac{major}' + ('-arm64' if platform.machine() == 'arm64' else '')
        pattern = '*/*.app/Contents/MacOS/*'
    revision = browser.get('revisionOverrides', {}).get(host, browser['revision'])
    directory = browser_root / f"chromium-{revision}"
    return next((path for path in directory.glob(pattern) if path.is_file()), None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--no-chromium", dest="enabled", action="store_false")
    mode.add_argument("--with-chromium", dest="enabled", action="store_true")
    parser.set_defaults(enabled=None)
    setup_chromium(Path(__file__).resolve().parents[2], parser.parse_args().enabled)
