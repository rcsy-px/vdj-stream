import os
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from backend.app import browser_tools, main
from backend.app.diagnostics import Diagnostics


def test_setup_remembers_choice_and_only_removes_companion_chromium(tmp_path, monkeypatch):
    root = tmp_path / "Companion app"
    cache = root / "tools/playwright-browsers"
    external = tmp_path / "other-install"
    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", str(external))
    for path in (cache / "chromium-123", cache / "chromium_headless_shell-123",
                 cache / "firefox-123", cache / "chromium-other", external / "chromium-123"):
        path.mkdir(parents=True)
        (path / "INSTALLATION_COMPLETE").touch()
    (cache / "chromium-999").mkdir()  # Not an identified Playwright installation.
    calls = []
    monkeypatch.setattr(browser_tools.subprocess, "run",
                        lambda cmd, **kwargs: calls.append((cmd, kwargs["env"]["PLAYWRIGHT_BROWSERS_PATH"])))
    browser_tools.setup_chromium(root)
    assert len(calls) == 1 and calls[0][1] == str(cache.resolve())
    browser_tools.setup_chromium(root, False)
    browser_tools.setup_chromium(root)
    assert len(calls) == 1 and not browser_tools.chromium_enabled(root)
    assert {path.name for path in cache.iterdir()} == {"firefox-123", "chromium-other", "chromium-999"}
    assert (external / "chromium-123/INSTALLATION_COMPLETE").exists()
    browser_tools.setup_chromium(root, True)
    assert len(calls) == 2 and browser_tools.chromium_enabled(root)


@pytest.mark.parametrize("redirect", ["cache", "build"])
def test_cleanup_skips_linked_browsers(tmp_path, redirect):
    cache = tmp_path / "tools/playwright-browsers"
    link = cache if redirect == "cache" else cache / "chromium-123"
    link.parent.mkdir(parents=True)
    external = tmp_path / "elsewhere"
    build = external / "chromium-123" if redirect == "cache" else external
    build.mkdir(parents=True)
    marker = build / "INSTALLATION_COMPLETE"
    marker.touch()
    if os.name == "nt":
        from _winapi import CreateJunction
        CreateJunction(str(external), str(link))
    else:
        link.symlink_to(external, target_is_directory=True)
    browser_tools.setup_chromium(tmp_path, False)
    assert marker.exists() and link.resolve() == external.resolve()


def test_control_panel_stages_choice_without_interrupting_search(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(main, "chromium_active", True)
    headers = {"X-Shutdown-Token": main.shutdown_token}
    endpoint = "/api/chromium"
    with TestClient(main.app, client=("203.0.113.1", 1234)) as remote:
        assert remote.post(endpoint, headers=headers, json={"enabled": False}).status_code == 403
    with TestClient(main.app) as client:
        assert client.post(endpoint, json={"enabled": False}).status_code == 403
        assert client.post(endpoint, json={"enabled": "false"}, headers=headers).status_code == 422
        assert browser_tools.chromium_enabled(tmp_path)
        tools = client.post(endpoint, json={"enabled": False}, headers=headers).json()
        assert tools["chromiumEnabled"] and not tools["chromiumOnNextStart"]
        assert not browser_tools.chromium_enabled(tmp_path)
        assert client.post(endpoint, json={"enabled": True}, headers=headers).json()["chromiumOnNextStart"]
        assert browser_tools.chromium_enabled(tmp_path)


@pytest.mark.parametrize("active", [False, True])
async def test_failed_search_and_health_respect_browser_preference(monkeypatch, tmp_path, active):
    monkeypatch.setattr(main, "chromium_active", active)
    monkeypatch.setattr(main, "chromium_executable", lambda _: None)
    monkeypatch.setattr(main.settings, "ytdlp_exe", tmp_path / "yt-dlp")
    monkeypatch.setattr(main.settings, "ffmpeg_bin", tmp_path)
    main.settings.ytdlp_exe.touch()
    (tmp_path / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")).touch()
    assert main._health_payload()["ok"] is (not active)
    monkeypatch.setattr(main.library, "search_source", lambda: "youtube")
    monkeypatch.setattr(main.cache, "get", AsyncMock(return_value=None))
    monkeypatch.setattr(main.ytdlp_search, "search", AsyncMock(side_effect=RuntimeError("offline")))
    fallback = AsyncMock(return_value=[])
    monkeypatch.setattr(main.browser_search, "search", fallback)
    result = await main.search("test", 3)
    assert fallback.await_count == int(active)
    assert bool(result.error) is (not active)


async def test_diagnostics_without_browser_still_checks_audio(monkeypatch):
    engine = SimpleNamespace(installed_version=AsyncMock(return_value="test"))
    search = SimpleNamespace(search=AsyncMock(return_value=[SimpleNamespace(videoId="abcdefghijk")]))
    resolver = SimpleNamespace(resolve=AsyncMock(return_value=SimpleNamespace(format=SimpleNamespace(ext="m4a"))))

    async def sample():
        yield b"test"

    audio = SimpleNamespace(status_code=206, body_iterator=sample(), cleanup=AsyncMock())
    monkeypatch.setattr("backend.app.diagnostics.proxy_youtube_stream", AsyncMock(return_value=audio))
    result = await Diagnostics(search, None, resolver, engine).run()
    assert result["ok"]
    assert [row["name"] for row in result["checks"]] == [
        "YouTube engine", "YouTube search", "Audio resolution", "Audio delivery"]
    audio.cleanup.assert_awaited_once()
