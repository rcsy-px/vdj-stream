"""Maintain local-file playlists without changing VirtualDJ's database or settings."""
import logging
from pathlib import Path
import sqlite3
import threading
import uuid

log = logging.getLogger(__name__)


class LocalDownloadPlaylist:
    filename = 'Companion Downloads.m3u8'

    def __init__(self, root):
        self.path = Path(root) / 'playlists' / self.filename
        self.lock = threading.Lock()
        self.status = {'filename': self.filename, 'tracks': 0, 'ready': False, 'error': None}

    def refresh(self, items):
        # Polling runs in a worker thread; download completion runs on the event loop.
        with self.lock:
            temporary = None
            try:
                rows = ['#EXTM3U', f'#PLAYLIST:{self.path.stem}']
                count = 0
                for title, artist, duration, path in items():
                    # Paths are relative to the playlist so moving/backing up the
                    # whole library does not break it or expose a user home path.
                    if any(c in path.name for c in '\r\n'):
                        continue
                    title = title.replace('\r', ' ').replace('\n', ' ')
                    artist = artist.replace('\r', ' ').replace('\n', ' ')
                    seconds = int(duration or 0)
                    # EXTVDJ is tag-delimited text, not XML: VirtualDJ displays
                    # entities such as &amp; literally. Keep ampersands and use
                    # readable angle marks so titles cannot inject closing tags.
                    vdj_title = title.replace('<', '‹').replace('>', '›')
                    vdj_artist = artist.replace('<', '‹').replace('>', '›')
                    # VirtualDJ uses its own metadata extension when importing
                    # local files; EXTINF alone leaves ID-based filenames visible.
                    rows += [f'#EXTINF:{seconds},{artist} - {title}',
                             f'#EXTVDJ:<artist>{vdj_artist}</artist>'
                             f'<title>{vdj_title}</title><songlength>{seconds}</songlength>',
                             '../media/' + path.name]
                    count += 1
                data = ('\n'.join(rows) + '\n').encode('utf-8')
                self.path.parent.mkdir(parents=True, exist_ok=True)
                if not self.path.is_file() or self.path.read_bytes() != data:
                    temporary = self.path.with_name(f'.companion-{uuid.uuid4().hex}.tmp')
                    temporary.write_bytes(data)
                    temporary.replace(self.path)
                self.status = {'filename': self.filename, 'tracks': count, 'ready': True, 'error': None}
            except (OSError, ValueError, sqlite3.Error) as exc:
                log.warning('Could not refresh %s: %s', self.filename, exc)
                self.status = {**self.status, 'ready': False,
                               'error': 'Could not refresh the local playlist. Close programs using it and retry.'}
            finally:
                if temporary is not None:
                    try:
                        temporary.unlink(missing_ok=True)
                    except OSError:
                        log.warning('Could not remove a temporary local playlist file.')
            return dict(self.status)


class LocalSetlistPlaylist(LocalDownloadPlaylist):
    # Keep one stable file that VirtualDJ users can bookmark across list changes.
    filename = 'Companion Setlist.m3u8'
