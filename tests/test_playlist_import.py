import json
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.library import Library
from backend.app.library_api import routes
from backend.app.playlist_import import Track, from_csv, playlist_url
from backend.app.ytdlp_runner import YtDlpBusyError


ENDPOINT = '/api/library/setlists/import'
HEADERS = {'X-Shutdown-Token': 'secret'}
LINK = 'https://music.youtube.com/playlist?list=PLabcdefghijk&si=ignore-me'
CSV = 'Video ID,Time Added\nabcdefghijk,\n12345678901,\nabcdefghijk,\n'


@pytest.fixture
def library(tmp_path):
    lib = Library(tmp_path / 'library', AsyncMock(), tmp_path)
    lib.initialize()
    return lib


@pytest.fixture
def client(library):
    app = FastAPI()
    app.include_router(routes(library, 'secret'))
    with TestClient(app) as client:
        yield client


def test_import_setlist_and_native_folder_are_ordered_and_persistent(library, client):
    first = {'playlist_title': 'DJ & friends', 'title': 'Árvíz\tMix\n🎧', 'channel': 'Artist',
             'duration': 125.8, 'id': 'abcdefghijk'}
    rows = [first, dict(first, title='duplicate'), dict(first, id='invalid'),
            dict(first, id='XYZXYZXYZ12', title='[Private video]'),
            dict(first, id='12345678901', title='Next', availability='unlisted')]
    library.runner.run.return_value = '\n'.join(map(json.dumps, rows))
    library.add('abcdefghijk')
    response = client.post(ENDPOINT, json={'link': LINK, 'mode': 'video'}, headers=HEADERS)
    assert response.status_code == 200
    result = response.json()
    assert result == {'id': library.active(), 'imported': 2, 'skipped': 3}
    args, kwargs = library.runner.run.call_args
    assert args[-1] == 'https://www.youtube.com/playlist?list=PLabcdefghijk'
    assert '--flat-playlist' in args and '--skip-download' in args and kwargs['log_errors'] is False
    key = 'set-' + result['id']
    assert key + '\tSetlist: DJ & friends' in client.get('/api/vdj/source/folders').text
    native = client.get('/api/vdj/source/folder/' + key).text.splitlines()
    assert native[0].split('\t') == ['video:abcdefghijk', 'Árvíz Mix 🎧', 'Artist', '125',
                                     'https://i.ytimg.com/vi/abcdefghijk/hqdefault.jpg', '1']
    assert native[1].startswith('video:12345678901\tNext\t')
    restarted = Library(library.root, None, library.ffmpeg)
    restarted.initialize()
    assert restarted.tsv(key).splitlines() == native
    assert restarted.tracks('set-default')[0]['id'] == 'abcdefghijk'
    assert restarted.state()['downloads'] == [] and restarted.playback_mode() == 'audio'


@pytest.mark.parametrize('bad', [
    'file:///playlist?list=PLabcdefghijk', 'https://youtube.com@127.0.0.1/?list=PLabcdefghijk',
    'https://youtube.com.invalid/?list=PLabcdefghijk', 'https://youtube.com/watch?v=abcdefghijk',
    LINK + '&list=PLabcdefghijk', LINK.replace('PLabcdefghijk', 'PLabcdefghij%2Fetc'),
    LINK.replace('PLabcdefghijk', 'RDabcdefghijk'), '--exec calculator',
])
def test_rejects_non_playlist_inputs_before_fetch(library, client, bad):
    assert client.post(ENDPOINT, json={'link': bad}, headers=HEADERS).status_code == 400
    library.runner.run.assert_not_called()
    assert library.active() == 'default'


def test_watch_links_strip_video_and_tracking_parameters():
    assert playlist_url('https://youtu.be/abcd?si=123&list=PLabcdefghijk&index=3') == (
        'https://www.youtube.com/playlist?list=PLabcdefghijk')


def test_import_authorization_busy_and_failure_leave_library_unchanged(library, client):
    assert client.post(ENDPOINT, json={'link': LINK}).status_code == 403
    for data in ({}, {'csv': CSV, 'link': LINK}, {'csv': 'invalid'}):
        assert client.post(ENDPOINT, json=data, headers=HEADERS).status_code == 400
    library.runner.run.assert_not_called()
    for error, code in [(TimeoutError(), 502), (RuntimeError('sensitive input'), 502),
                        (YtDlpBusyError('busy'), 503)]:
        library.runner.run.side_effect = error
        response = client.post(ENDPOINT, json={'link': LINK}, headers=HEADERS)
        assert response.status_code == code and 'sensitive input' not in response.text
    library.runner.run.side_effect = None
    for value, code in [('', 400), ('bad JSON', 502), ('{"playlist_count":501}', 400)]:
        library.runner.run.return_value = value
        assert client.post(ENDPOINT, json={'link': LINK}, headers=HEADERS).status_code == code
    assert library.state()['lists'] == [{'id': 'default', 'name': 'My setlist'}]
    assert library.active() == 'default'


def test_offline_csv_uses_existing_metadata_without_overwriting_sets(library, client, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail('Offline Takeout import must not contact YouTube')
    monkeypatch.setattr(httpx, 'AsyncClient', forbidden)
    original = library.create_list('Mix', tracks=[Track('abcdefghijk', 'Known title', 'Artist', 7)])
    result = client.post(ENDPOINT, json={'csv': CSV, 'name': 'Mix'}, headers=HEADERS).json()
    assert result['imported'] == 2 and result['skipped'] == 1
    assert dict(library.folders())['set-' + result['id']] == 'Setlist: Mix (2)'
    assert [t['title'] for t in library.tracks('set-' + result['id'])] == ['Known title', '12345678901']
    assert len(library.tracks('set-' + original)) == 1
    assert library.tracks('set-' + original)[0]['duration'] == 7
    library.runner.run.assert_not_called()


async def test_csv_lookup_sends_only_video_ids_and_keeps_unavailable_entries(monkeypatch):
    def respond(request):
        assert request.url.host == 'www.youtube.com' and request.url.path == '/oembed'
        assert request.url.params['url'].startswith('https://www.youtube.com/watch?v=')
        assert not request.headers.get('cookie') and not request.headers.get('authorization')
        if request.url.params['url'].endswith('abcdefghijk'):
            return httpx.Response(200, json={'title': 'The song', 'author_name': 'The artist'})
        return httpx.Response(404)
    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, 'AsyncClient',
                        lambda **kw: original(transport=httpx.MockTransport(respond), **kw))
    tracks, skipped = await from_csv(CSV, lookup=True)
    assert tracks == [Track('abcdefghijk', 'The song', 'The artist'), Track('12345678901')]
    assert skipped == 1


def test_setlist_import_rolls_back_after_invalid_entry(library):
    with pytest.raises(ValueError):
        library.create_list('Broken', tracks=[Track('abcdefghijk', 'Song'), Track('bad')])
    assert library.active() == 'default'
    with library.db() as db:
        assert db.execute('SELECT count(*) FROM lists').fetchone()[0] == 1
        assert db.execute('SELECT count(*) FROM tracks').fetchone()[0] == 0
        assert db.execute('SELECT count(*) FROM entries').fetchone()[0] == 0
