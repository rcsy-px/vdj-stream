"""Import playlist snapshots without account credentials or media downloads."""

import asyncio
from dataclasses import dataclass
import json
import re
from urllib.parse import parse_qs, urlsplit

import httpx

from .library import ID
from .takeout import MAX_TRACKS, parse_takeout
from .ytdlp_runner import YtDlpBusyError


@dataclass(frozen=True)
class Track:
    id: str
    title: str = ''
    artist: str = ''
    duration: int = 0


def _text(value, limit=300):
    if not isinstance(value, str):
        return ''
    return ' '.join(value.replace('\x00', '').split())[:limit]


def playlist_url(link: str) -> str:
    """Only use the list ID. Never pass a pasted URL or its other arguments to yt-dlp."""
    invalid = 'Paste a YouTube or YouTube Music playlist link containing list=.'
    try:
        url = urlsplit(link.strip())
        values = parse_qs(url.query, keep_blank_values=True, max_num_fields=50).get('list', [])
    except ValueError as exc:
        raise ValueError(invalid) from exc
    if (url.scheme not in ('http', 'https')
            or url.netloc.lower() not in ('youtube.com', 'www.youtube.com', 'm.youtube.com',
                                           'music.youtube.com', 'youtu.be')
            or len(values) != 1 or not re.fullmatch(r'[A-Za-z0-9_-]{10,100}', values[0])):
        raise ValueError(invalid)
    if values[0].startswith('RD'):
        raise ValueError('YouTube Mixes are dynamic. Please use a saved playlist link.')
    return 'https://www.youtube.com/playlist?list=' + values[0]


async def from_link(runner, link: str) -> tuple[str, list[Track], int]:
    url = playlist_url(link)
    try:
        # A compact JSON record per item keeps large thumbnail/description fields out
        # of memory. Fetch one extra row to detect truncation even without a count.
        output = await runner.run(
            '--flat-playlist', '--skip-download', '--no-warnings', '--playlist-end', str(MAX_TRACKS + 1),
            '--print', '%(.{id,playlist_title,title,channel,uploader,duration,availability,playlist_count})j',
            '--', url, timeout=45, log_errors=False)
    except YtDlpBusyError:
        raise
    except (RuntimeError, OSError, TimeoutError) as exc:
        raise RuntimeError('Could not read the playlist. Check the link, connection and yt-dlp version. '
                           'For a private playlist, use a Google Takeout CSV.') from exc
    rows = output.splitlines()
    tracks = {}
    name = ''
    for line in rows:
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise RuntimeError('Incomplete playlist data. Try again or update yt-dlp.') from exc
        if not isinstance(row, dict):
            raise RuntimeError('Invalid playlist data. Try again or update yt-dlp.')
        count = row.get('playlist_count')
        if len(rows) > MAX_TRACKS or (isinstance(count, int) and count > MAX_TRACKS):
            raise ValueError(f'Import up to {MAX_TRACKS} tracks at a time. Split this playlist first.')
        name = name or _text(row.get('playlist_title'), 80)
        key, title = row.get('id'), _text(row.get('title'))
        if (not isinstance(key, str) or not ID.fullmatch(key) or key in tracks
                or not title or title.lower() in ('[private video]', '[deleted video]')
                or row.get('availability') in ('private', 'premium_only', 'subscriber_only', 'needs_auth')):
            continue
        duration = row.get('duration')
        artist = _text(row.get('channel') or row.get('uploader'))
        tracks[key] = Track(key, title, artist, int(duration) if isinstance(duration, (int, float))
                            and 0 < duration < 2**31 else 0)
    if not tracks:
        raise ValueError('No accessible tracks found. For a private playlist, use a Google Takeout CSV.')
    return name or 'YouTube playlist', list(tracks.values()), len(rows) - len(tracks)


async def from_csv(text: str, lookup: bool) -> tuple[list[Track], int]:
    keys, skipped = parse_takeout(text)
    tracks = [Track(key) for key in keys]
    if not lookup:
        return tracks, skipped

    # Takeout normally contains IDs only. Looking up individual titles is opt-in.
    # Keep the original order and all IDs even if YouTube is unavailable.
    pending = iter(enumerate(keys))
    async with httpx.AsyncClient(timeout=5, follow_redirects=False) as client:
        async def worker():
            for index, key in pending:
                try:
                    response = await client.get('https://www.youtube.com/oembed', params={
                        'url': 'https://www.youtube.com/watch?v=' + key, 'format': 'json'})
                    if response.status_code == 429:
                        return
                    if response.is_success:
                        data = response.json()
                        if isinstance(data, dict) and (title := _text(data.get('title'))):
                            tracks[index] = Track(key, title, _text(data.get('author_name')))
                except (httpx.HTTPError, ValueError):
                    continue
        try:
            async with asyncio.timeout(45):
                await asyncio.gather(*(worker() for _ in range(4)))
        except TimeoutError:
            pass
    return tracks, skipped
