from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from backend.app import library_api
from backend.app.library import Library


HEADERS = {'X-Shutdown-Token': 'test-token'}
CHECK = '/api/library/stems/check'
ENABLE = '/api/library/stems/enable'


@pytest.fixture
def panel(tmp_path):
    home = tmp_path / 'VirtualDJ'
    home.mkdir()
    (home / 'settings.xml').write_text(
        '<settings><performance><stemsSavedStems modified="yes">Manual</stemsSavedStems>'
        '<stemsRealtimeSeparation>Always</stemsRealtimeSeparation>'
        '<stemsSavedFolder>private-folder</stemsSavedFolder></performance>'
        '<user>private-name</user></settings>', encoding='utf-8')
    library = Library(tmp_path / 'library', None, tmp_path, history_home=home)
    library.initialize()
    app = FastAPI()
    app.state.busy = False
    app.include_router(library_api.routes(library, 'test-token', lambda: app.state.busy))
    return app, home


def test_settings_are_local_authorized_and_separate_from_library_state(panel):
    app, home = panel
    original = (home / 'settings.xml').read_bytes()
    with TestClient(app) as client, TestClient(app, client=('192.0.2.1', 1234)) as remote:
        for endpoint in (CHECK, ENABLE):
            payload = {'confirm': True}
            assert client.post(endpoint, json=payload).status_code == 403
            assert remote.post(endpoint, headers=HEADERS, json=payload).status_code == 403
        checked = client.post(CHECK, headers=HEADERS).json()
        assert isinstance(checked.pop('canEnable'), bool)
        assert checked == {'mode': 'Manual', 'separation': 'Always', 'customFolder': True}
        assert 'private-' not in client.get('/api/library').text
        for payload in ({}, {'confirm': 'true'}, {'confirm': 1}):
            assert client.post(ENABLE, headers=HEADERS, json=payload).status_code == 422
        assert client.post(ENABLE, headers=HEADERS, json={'confirm': False}).status_code == 400
        app.state.busy = True
        assert client.post(ENABLE, headers=HEADERS, json={'confirm': True}).status_code == 409
    assert (home / 'settings.xml').read_bytes() == original
    assert list(home.iterdir()) == [home / 'settings.xml']


def test_stems_enable_uses_only_the_configured_home_and_reports_errors(panel, monkeypatch):
    app, home = panel
    expected = {'mode': 'Automatic', 'separation': 'Always', 'customFolder': True, 'canEnable': False}
    calls = []

    def enable(folder):
        calls.append(folder)
        if len(calls) == 1:
            raise RuntimeError('Close VirtualDJ first.')
        if len(calls) == 2:
            raise PermissionError('private-path')
        return expected

    monkeypatch.setattr(library_api, 'enable_automatic_stems', enable)
    with TestClient(app) as client:
        payload = {'confirm': True, 'home': 'untrusted'}
        failed = client.post(ENABLE, headers=HEADERS, json=payload)
        assert failed.status_code == 409 and failed.json()['detail'] == 'Close VirtualDJ first.'
        failed = client.post(ENABLE, headers=HEADERS, json=payload)
        assert failed.status_code == 503 and 'private-path' not in failed.text
        assert client.post(ENABLE, headers=HEADERS, json=payload).json() == expected
    assert calls == [home] * 3
