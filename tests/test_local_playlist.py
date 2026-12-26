from pathlib import Path
import shutil
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from backend.app.library import Library
from backend.app.library_api import routes

TRACK = 'abcdefghijk'


@pytest.fixture
def library(tmp_path):
    lib = Library(tmp_path / 'Library with spaces', None, tmp_path / 'ffmpeg', history_home=tmp_path / 'vdj')
    lib.initialize()
    lib.remember([SimpleNamespace(videoId=TRACK, title='Árvíz #1\n#EXTINF:999,injection',
                                  channelName='Artist', durationSeconds=12, thumbnailUrl='')])
    return lib


def saved(lib, track=TRACK, filename='audio-Árvíz #1.m4a', state='ready', content=b'audio'):
    path = lib.root / 'media' / filename
    path.write_bytes(content)
    with lib.db() as db:
        db.execute('INSERT OR REPLACE INTO downloads(track,state,filename,size) VALUES (?,?,?,?)',
                   (track, state, filename, len(content)))
    return path


def entries(lib):
    return [line for line in lib.local_playlist.path.read_text(encoding='utf-8').splitlines()
            if line and not line.startswith('#')]


def test_playlist_has_local_unicode_paths_and_survives_relocation(library, tmp_path):
    path = saved(library)
    video = saved(library, 'video:' + TRACK, 'video-title.mp4')
    status = library.refresh_local_playlist()
    assert status['ready'] and status['tracks'] == 2
    assert {(library.local_playlist.path.parent / p).resolve() for p in entries(library)} == {path, video}
    text = library.local_playlist.path.read_text(encoding='utf-8')
    assert 'http://' not in text and 'netsearch://' not in text and str(library.root) not in text
    assert text.count('\n#EXTINF:') == 2  # Metadata cannot inject playlist lines.
    moved = tmp_path / 'Moved library'
    shutil.copytree(library.root, moved)
    assert all((moved / 'playlists' / p).is_file() for p in entries(library))
    # Existing setlist exports retain their online IDs.
    library.add(TRACK)
    assert 'netsearch://plugin-VDJ Companion Source/' + TRACK in library.export('default')


@pytest.mark.parametrize('state,content,exists', [
    ('queued', b'audio', True), ('downloading', b'audio', True),
    ('failed', b'audio', True), ('ready', b'', True), ('ready', b'audio', False),
])
def test_unusable_files_are_excluded(library, state, content, exists):
    path = saved(library, state=state, content=content)
    if not exists:
        path.unlink()
    assert library.refresh_local_playlist()['tracks'] == 0
    assert entries(library) == []
    assert library.media(TRACK) is None
    assert library.tracks('downloads') == []
    if state == 'ready':
        assert library.state()['downloads'][0]['state'] == 'missing'


def test_virtualdj_metadata_preserves_ampersands_without_tag_or_line_injection(library):
    library.remember([SimpleNamespace(videoId=TRACK, title='A & B <live>\n#EXTVDJ:fake',
                                     channelName='Artist </artist>\r& Friends',
                                     durationSeconds=42, thumbnailUrl='')])
    saved(library)
    library.refresh_local_playlist()
    lines = library.local_playlist.path.read_text(encoding='utf-8').splitlines()
    metadata = [line.removeprefix('#EXTVDJ:') for line in lines if line.startswith('#EXTVDJ:')]
    assert len(metadata) == 1
    assert metadata[0] == ('<artist>Artist ‹/artist› & Friends</artist>'
                           '<title>A & B ‹live› #EXTVDJ:fake</title><songlength>42</songlength>')


def test_outside_library_path_is_never_exported(library, tmp_path):
    outside = tmp_path / 'private.m4a'
    outside.write_bytes(b'audio')
    with library.db() as db:
        db.execute("INSERT INTO downloads(track,state,filename) VALUES (?,'ready',?)", (TRACK, str(outside)))
    assert library.refresh_local_playlist()['tracks'] == 0


def test_restart_external_deletion_and_no_unnecessary_rewrites(library):
    path = saved(library)
    restarted = Library(library.root, None, library.ffmpeg)
    restarted.initialize()
    assert restarted.local_playlist.status['tracks'] == 1
    stamp = restarted.local_playlist.path.stat().st_mtime_ns
    restarted.refresh_local_playlist()
    assert restarted.local_playlist.path.stat().st_mtime_ns == stamp
    path.unlink()
    assert restarted.refresh_local_playlist()['tracks'] == 0


async def test_removal_updates_playlist_but_preserves_user_stems(library):
    path = saved(library, filename=f'audio-{TRACK}.m4a')
    stems = path.with_suffix('.vdjstems')
    stems.write_bytes(b'VirtualDJ managed file')
    library.refresh_local_playlist()
    await library.delete(TRACK)
    assert entries(library) == [] and stems.is_file()


async def test_recovery_updates_playlist(library, monkeypatch):
    path = library.root / 'media' / f'audio-{TRACK}.m4a'
    path.write_bytes(b'audio')
    async def validate(*args):
        pass
    monkeypatch.setattr(library, 'validate_media', validate)
    assert await library.recover_media(TRACK) == path
    assert library.local_playlist.status['tracks'] == 1


@pytest.mark.parametrize('video', [False, True])
async def test_download_completion_updates_playlist(library, monkeypatch, video):
    track = ('video:' if video else '') + TRACK
    async def download(*args):
        target = Path(args[args.index('-o') + 1].replace('%(ext)s', 'mp4' if video else 'm4a'))
        target.write_bytes(b'complete media')
    async def validate(*args):
        pass
    monkeypatch.setattr(library, 'run_download', download)
    monkeypatch.setattr(library, 'validate_media', validate)
    library.enqueue(track)
    await library.tasks[track]
    assert library.local_playlist.status['tracks'] == 1
    assert (library.local_playlist.path.parent / entries(library)[0]).resolve() == library.media(track)


def test_locked_playlist_keeps_previous_file_and_recovers(library, monkeypatch):
    original = library.local_playlist.path.read_bytes()
    saved(library)
    original_replace = Path.replace
    def blocked(path, target):
        if target == library.local_playlist.path:
            raise PermissionError('Playlist is open')
        return original_replace(path, target)
    with monkeypatch.context() as patch:
        patch.setattr(Path, 'replace', blocked)
        assert not library.refresh_local_playlist()['ready']
        assert library.local_playlist.path.read_bytes() == original
    assert not list(library.local_playlist.path.parent.glob('*.tmp'))
    assert library.refresh_local_playlist()['tracks'] == 1
    assert library.local_playlist.status['error'] is None


def test_playlist_endpoints_require_local_token_and_open_only_folder(library, monkeypatch):
    opened = []
    monkeypatch.setattr(library, '_open_folder', opened.append)
    app = FastAPI()
    app.include_router(routes(library, 'secret'))
    headers = {'X-Shutdown-Token': 'secret'}
    with TestClient(app) as client:
        for action in ('refresh', 'open-folder'):
            assert client.post('/api/library/local-playlist/' + action).status_code == 403
        saved(library)
        assert client.post('/api/library/local-playlist/refresh', headers=headers).json()['tracks'] == 1
        assert client.post('/api/library/local-playlist/open-folder', headers=headers).status_code == 200
        assert opened == [library.local_playlist.path.parent]
        assert client.get('/api/library').json()['localPlaylist']['ready']
    with TestClient(app, client=('203.0.113.1', 1234)) as remote:
        assert remote.post('/api/library/local-playlist/refresh', headers=headers).status_code == 403


def test_macos_opens_playlist_directory_as_one_argument(library, monkeypatch):
    calls = []
    monkeypatch.setattr('backend.app.library.sys', SimpleNamespace(platform='darwin'))
    monkeypatch.setattr('backend.app.library.subprocess.run', lambda args, **kwargs: calls.append((args, kwargs)))
    library.open_local_playlist_folder()
    assert calls == [(['open', str(library.root / 'playlists')],
                      {'check': True, 'timeout': 10, 'capture_output': True})]
