import asyncio
import subprocess
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, Field
from .library import track_parts, clean, vdj_home
from .playlist_import import from_csv, from_link
from .stem_settings import enable_automatic_stems, read_stem_settings
from .takeout import MAX_CSV_BYTES
from .ytdlp_runner import YtDlpBusyError


class ListName(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class PlaybackSettings(BaseModel):
    mode: Literal['audio', 'video']


class FilenameSettings(BaseModel):
    mode: Literal['id', 'title']


class SearchSettings(BaseModel):
    source: Literal['youtube', 'music_songs', 'music_videos']


class StemConfirmation(BaseModel):
    confirm: bool = Field(strict=True)


class PlaylistImport(BaseModel):
    mode: Literal['audio', 'video'] = 'audio'
    name: str = Field(default='', max_length=80)
    link: str = Field(default='', max_length=2048)
    csv: str = Field(default='', max_length=MAX_CSV_BYTES)
    lookup: bool = Field(default=False, strict=True)


def routes(library, token, app_busy=lambda: False):
    router = APIRouter()

    def authorize(request):
        if not request.client or request.client.host not in ('127.0.0.1', '::1', 'testclient') or request.headers.get('x-shutdown-token') != token:
            raise HTTPException(403, 'Use the local Companion panel or plugin.')
        if app_busy():
            raise HTTPException(409, 'Wait for the application update to finish.')

    @router.get('/api/library/native-token', response_class=PlainTextResponse)
    async def native_token(request: Request):
        if (not request.client or request.client.host not in ('127.0.0.1', '::1', 'testclient')
                or request.headers.get('x-vdj-companion') != '1'
                or request.headers.get('origin') or request.headers.get('sec-fetch-site')):
            raise HTTPException(403, 'Native plugin only.')
        return PlainTextResponse(token, headers={'Cache-Control': 'no-store'})

    @router.get('/api/library')
    async def state():
        return library.state()

    @router.post('/api/library/playback')
    async def playback(request: Request, body: PlaybackSettings):
        authorize(request)
        library.set_playback_mode(body.mode)
        return {'ok': True}

    @router.post('/api/library/open-download-folder')
    async def open_download_folder(request: Request):
        authorize(request)
        try:
            await asyncio.to_thread(library.open_download_folder)
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            raise HTTPException(503, 'Could not open the download folder. Try again from the computer running Companion.') from exc
        return {'ok': True}

    @router.post('/api/library/filenames')
    async def filenames(request: Request, body: FilenameSettings):
        authorize(request)
        library.set_filename_mode(body.mode)
        return {'ok': True}

    def settings_home():
        return library.history_home if library.history_home is not None else vdj_home()

    @router.post('/api/library/stems/check')
    async def check_stems(request: Request):
        authorize(request)
        return await asyncio.to_thread(read_stem_settings, settings_home())

    @router.post('/api/library/stems/enable')
    async def enable_stems(request: Request, body: StemConfirmation):
        authorize(request)
        if not body.confirm:
            raise HTTPException(400, 'Confirm the change to VirtualDJ settings first.')
        try:
            return await asyncio.to_thread(enable_automatic_stems, settings_home())
        except RuntimeError as exc:
            raise HTTPException(409, str(exc)) from exc
        except OSError as exc:
            raise HTTPException(503, 'Could not save VirtualDJ settings. Check folder permissions.') from exc

    @router.post('/api/library/local-playlist/refresh')
    async def refresh_local_playlist(request: Request):
        authorize(request)
        result = await asyncio.to_thread(library.refresh_local_playlist)
        if not result['ready']:
            raise HTTPException(503, result['error'])
        if not library.local_setlist.status['ready']:
            raise HTTPException(503, 'Could not refresh Companion Setlist.m3u8. Close programs using it and retry.')
        return result

    @router.post('/api/library/local-playlist/open-folder')
    async def open_local_playlist_folder(request: Request):
        authorize(request)
        try:
            await asyncio.to_thread(library.open_local_playlist_folder)
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            raise HTTPException(503, 'Could not open the local playlist folder. Refresh the playlist and try again.') from exc
        return {'ok': True}

    @router.post('/api/library/search-source')
    async def search_source(request: Request, body: SearchSettings):
        authorize(request)
        library.set_search_source(body.source)
        return {'ok': True}

    @router.post('/api/library/setlists')
    async def create(request: Request, body: ListName):
        authorize(request)
        try:
            return {'id': library.create_list(body.name)}
        except ValueError as exc:
            raise HTTPException(400, str(exc))

    @router.post('/api/library/setlists/import')
    async def import_playlist(request: Request, body: PlaylistImport):
        authorize(request)
        if bool(body.link) == bool(body.csv):
            raise HTTPException(400, 'Provide one playlist link or one Takeout CSV.')
        if library.playlist_import.locked():
            raise HTTPException(409, 'Wait for the current playlist import to finish.')
        async with library.playlist_import:
            try:
                if body.link:
                    name, tracks, skipped = await from_link(library.runner, body.link)
                else:
                    name = 'Takeout playlist'
                    tracks, skipped = await from_csv(body.csv, body.lookup)
                key = library.create_list(body.name.strip() or name, tracks=tracks, video=body.mode == 'video')
            except ValueError as exc:
                raise HTTPException(400, str(exc)) from exc
            except YtDlpBusyError as exc:
                raise HTTPException(503, str(exc)) from exc
            except RuntimeError as exc:
                raise HTTPException(502, str(exc)) from exc
            result = {'id': key, 'imported': len(tracks), 'skipped': skipped}
            if body.csv and body.lookup:
                result['unresolved'] = sum(not item.title for item in tracks)
            return result

    @router.post('/api/library/setlists/{key}/activate')
    async def activate(key: str, request: Request):
        authorize(request)
        try:
            library.activate(key)
        except ValueError as exc:
            raise HTTPException(404, str(exc))
        return {'ok': True}

    @router.get('/api/library/setlists/{key}/export')
    async def export(key: str):
        return PlainTextResponse(library.export(key), media_type='audio/x-mpegurl',
            headers={'Content-Disposition': 'attachment; filename="companion-setlist.m3u8"'})

    @router.post('/api/library/setlists/{key}/delete')
    async def delete_setlist(key: str, request: Request):
        authorize(request)
        try:
            library.delete_list(key)
        except ValueError as exc:
            raise HTTPException(400, str(exc))
        return {'ok': True}

    @router.get('/api/library/folders/{folder}')
    async def folder(folder: str):
        try:
            return library.tracks(folder)
        except ValueError as exc:
            raise HTTPException(404, str(exc))

    @router.post('/api/library/history/refresh')
    async def history(request: Request):
        authorize(request)
        import asyncio
        return {'imported': await asyncio.to_thread(library.import_history)}

    @router.post('/api/library/tracks/{track}/{action}')
    async def action(track: str, action: str, request: Request):
        authorize(request)
        try:
            video_id, _ = track_parts(track)
            if action == 'audio':
                library.enqueue(video_id)
            elif action == 'video':
                library.enqueue('video:' + video_id)
            elif action == 'add':
                library.add(track)
            elif action == 'remove':
                library.remove(track)
            elif action == 'cancel':
                # The native menu can start a video download from an audio
                # result (and vice versa). Panel rows always name the exact job.
                if request.headers.get('x-vdj-companion') == '1' and track not in library.tasks:
                    track = 'video:' + video_id if track == video_id else video_id
                await library.cancel(track)
            elif action == 'delete':
                await library.delete(track)
            else:
                raise ValueError('Unknown library action.')
        except ValueError as exc:
            raise HTTPException(400, str(exc))
        except OSError as exc:
            raise HTTPException(409, 'File is in use. Unload the track before removing its download.') from exc
        return {'ok': True}

    @router.get('/api/vdj/source/folders', response_class=PlainTextResponse)
    async def native_folders():
        return '\n'.join(key + '\t' + clean(name) for key, name in library.folders())

    @router.get('/api/vdj/source/folder/{folder}', response_class=PlainTextResponse)
    async def native_folder(folder: str):
        try:
            return library.tsv(folder)
        except ValueError as exc:
            raise HTTPException(404, str(exc))

    @router.api_route('/stream/library/{track}/{filename}', methods=['GET', 'HEAD'])
    async def media(track: str, filename: str):
        try:
            path = library.media(track)
        except ValueError as exc:
            raise HTTPException(400, str(exc))
        if not path:
            raise HTTPException(404, 'Saved media is not available. Download it again.')
        return FileResponse(path, filename=path.name, content_disposition_type='inline')

    return router
