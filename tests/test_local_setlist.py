from pathlib import Path
import stat
from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from backend.app.library import Library
from backend.app.library_api import routes
from backend.app.playlist_import import Track


FIRST = 'abcdefghijk'
SECOND = '12345678901'
VIDEO = 'video:' + FIRST


@pytest.fixture
def library(tmp_path):
    lib = Library(tmp_path / 'Local library', None, tmp_path / 'ffmpeg')
    lib.initialize()
    return lib


def save(lib, track, state='ready'):
    path = lib.root / 'media' / lib.download_filename(track, '.mp4' if track.startswith('video:') else '.m4a')
    path.write_bytes(b'local media')
    with lib.db() as db:
        db.execute('INSERT INTO downloads(track,state,filename) VALUES (?,?,?)', (track, state, path.name))
    return path


def paths(lib):
    lines = lib.local_setlist.path.read_text(encoding='utf-8').splitlines()
    assert lines[:2] == ['#EXTM3U', '#PLAYLIST:Companion Setlist']
    return [line for line in lines if line and not line.startswith('#')]


def test_active_setlist_preserves_order_and_exact_media_type(library):
    audio = save(library, FIRST)
    video = save(library, VIDEO)
    save(library, SECOND)
    library.refresh_local_playlist()
    library.add(VIDEO)
    library.add('video:' + SECOND)  # Only the audio version is available.
    library.add(FIRST)
    library.add(VIDEO)
    assert paths(library) == ['../media/' + video.name, '../media/' + audio.name]
    state = library.state()
    assert state['localSetlist'] == {'filename': 'Companion Setlist.m3u8', 'total': 3,
                                      'tracks': 2, 'ready': True, 'error': None}
    assert state['localPlaylist'] == {'filename': 'Companion Downloads.m3u8',
                                      'tracks': 3, 'ready': True, 'error': None}
    assert library.export('default').count('netsearch://') == 3
    library.remove(VIDEO)
    assert paths(library) == ['../media/' + audio.name]
    assert library.state()['localSetlist']['total'] == 2


def test_import_activation_restart_and_delete_update_the_same_file(library):
    audio = save(library, FIRST)
    video = save(library, VIDEO)
    other = save(library, 'video:' + SECOND)
    library.add(FIRST)
    path = library.local_setlist.path
    key = library.create_list('Mix / #1', tracks=[
        Track(SECOND, 'Zürich <live>', 'Artist & Friends', 12),
        Track(FIRST, 'Apple'),
    ], video=True)
    expected = ['../media/' + other.name, '../media/' + video.name]
    assert paths(library) == expected
    assert '<title>Zürich ‹live›</title>' in path.read_text(encoding='utf-8')
    assert '<title>Zürich ‹live›</title>' in library.local_playlist.path.read_text(encoding='utf-8')
    library.create_list('Empty')
    assert paths(library) == []
    library.activate(key)
    assert paths(library) == expected
    stamp = path.stat().st_mtime_ns
    restarted = Library(library.root, None, library.ffmpeg)
    restarted.initialize()
    assert paths(restarted) == expected
    assert path.stat().st_mtime_ns == stamp
    restarted.delete_list(key)
    assert restarted.local_setlist.path == path
    assert paths(restarted) == ['../media/' + audio.name]


def test_refresh_skips_nonready_missing_empty_and_outside_files(library, tmp_path):
    save(library, FIRST, 'failed')
    save(library, SECOND).write_bytes(b'')
    save(library, VIDEO).unlink()
    outside = tmp_path / 'unrelated.mp4'
    outside.write_bytes(b'outside')
    with library.db() as db:
        db.execute("INSERT INTO downloads(track,state,filename) VALUES (?,'ready',?)",
                   ('video:' + SECOND, str(outside)))
    for key in (FIRST, SECOND, VIDEO, 'video:' + SECOND):
        library.add(key)
    library.refresh_local_playlist()
    assert paths(library) == []
    assert library.state()['localSetlist']['total'] == 4


async def test_recovery_and_download_removal_keep_sidecars(library, monkeypatch):
    library.add(FIRST)
    audio = library.root / 'media' / f'audio-{FIRST}.m4a'
    audio.write_bytes(b'saved audio')
    monkeypatch.setattr(library, 'validate_media', AsyncMock())
    assert await library.recover_media(FIRST) == audio
    assert paths(library) == ['../media/' + audio.name]
    sidecar = audio.with_name(audio.name + '.vdjstems')
    assert library.state()['downloads'][0]['stemsFile'] is False
    sidecar.touch()
    assert library.state()['downloads'][0]['stemsFile'] is False
    sidecar.write_bytes(b'VirtualDJ managed')
    assert library.state()['downloads'][0]['stemsFile'] is True
    await library.delete(FIRST)
    assert paths(library) == []
    assert library.state()['localSetlist']['total'] == 1
    assert sidecar.read_bytes() == b'VirtualDJ managed'


def test_stems_indicator_ignores_directories_and_symlinks(library, tmp_path, monkeypatch):
    audio = save(library, FIRST)
    sidecar = audio.with_name(audio.name + '.vdjstems')
    sidecar.mkdir()
    assert library.state()['downloads'][0]['stemsFile'] is False
    sidecar.rmdir()
    target = tmp_path / 'unrelated.vdjstems'
    target.write_bytes(b'not adjacent')
    try:
        sidecar.symlink_to(target)
    except OSError:
        # Windows can require special privileges for real symlinks.
        original = Path.lstat
        sidecar.write_bytes(b'not a regular file according to lstat')
        monkeypatch.setattr(Path, 'lstat', lambda p: SimpleNamespace(st_mode=stat.S_IFLNK, st_size=16)
                            if p == sidecar else original(p))
    assert library.state()['downloads'][0]['stemsFile'] is False


@pytest.mark.parametrize('locked', ['local_playlist', 'local_setlist'])
def test_locked_file_does_not_block_other_playlist_or_folder(library, monkeypatch, locked):
    original_replace = Path.replace
    blocked = getattr(library, locked)
    original = blocked.path.read_bytes()
    opened = []
    monkeypatch.setattr(library, '_open_folder', opened.append)

    def replace(path, target):
        if target == blocked.path:
            raise PermissionError('File in use')
        return original_replace(path, target)

    with monkeypatch.context() as patch:
        patch.setattr(Path, 'replace', replace)
        save(library, FIRST)
        library.add(FIRST)
        library.open_local_playlist_folder()
        assert opened == [blocked.path.parent]
        assert blocked.path.read_bytes() == original
        assert not blocked.status['ready'] and blocked.status['error']
        available = library.local_playlist if locked == 'local_setlist' else library.local_setlist
        assert available.status['ready'] and available.status['tracks'] == 1
    library.refresh_local_playlist()
    assert blocked.status['ready'] and blocked.status['tracks'] == 1


def test_refresh_endpoint_reports_a_locked_active_setlist(library, monkeypatch):
    app = FastAPI()
    app.include_router(routes(library, 'token'))
    library.add(FIRST)
    save(library, FIRST)
    replace = Path.replace

    def locked(path, target):
        if target == library.local_setlist.path:
            raise PermissionError('File in use')
        return replace(path, target)

    with TestClient(app) as client:
        headers = {'X-Shutdown-Token': 'token'}
        with monkeypatch.context() as patch:
            patch.setattr(Path, 'replace', locked)
            response = client.post('/api/library/local-playlist/refresh', headers=headers)
            assert response.status_code == 503
            assert library.local_setlist.filename in response.json()['detail']
            assert library.local_playlist.status['ready']
        assert client.post('/api/library/local-playlist/refresh', headers=headers).status_code == 200
        assert client.get('/api/library').json()['localSetlist']['tracks'] == 1
