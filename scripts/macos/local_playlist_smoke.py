"""Exercise local playlists using the extracted app and real FFmpeg media.

Only run against a disposable test installation: it seeds its download library.
YouTube is replaced by local fixtures; media validation and library hooks are real.
"""
import argparse
import asyncio
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace


async def check(app, ffmpeg):
    sys.path.insert(0, str(app))
    from backend.app.library import Library

    library = Library(app / 'data/library', None, ffmpeg.parent)
    library.initialize()
    with library.db() as db:
        assert db.execute('SELECT COUNT(*) FROM downloads').fetchone()[0] == 0, 'Use an empty test library'
    track = 'abcdefghijk'
    library.remember([SimpleNamespace(videoId=track, title='Árvíz & rhythm <Live>',
                                     channelName='Fixture artist', durationSeconds=1, thumbnailUrl='')])
    with tempfile.TemporaryDirectory(prefix='Companion media fixtures ') as temporary:
        fixtures = Path(temporary)
        for video in (False, True):
            inputs = ['-f', 'lavfi', '-i', 'sine=frequency=440:duration=1']
            if video:
                inputs += ['-f', 'lavfi', '-i', 'color=c=black:s=160x90:r=10:d=1', '-c:v', 'libx264']
            subprocess.run([str(ffmpeg), '-v', 'error', *inputs, '-c:a', 'aac',
                            str(fixtures / ('sample.mp4' if video else 'sample.m4a'))], check=True, timeout=30)

        async def download(*args):
            video = '--merge-output-format' in args
            extension = 'mp4' if video else 'm4a'
            target = Path(args[args.index('-o') + 1].replace('%(ext)s', extension))
            shutil.copyfile(fixtures / f'sample.{extension}', target)

        library.run_download = download
        library.add('video:' + track)
        library.add(track)
        for key in (track, 'video:' + track):
            library.enqueue(key)
            await library.tasks[key]
            assert library.media(key) is not None, library.state()
        assert library.state()['localPlaylist']['tracks'] == 2
        playlist = library.local_playlist.path
        text = playlist.read_text(encoding='utf-8')
        assert '<title>Árvíz & rhythm ‹Live›</title>' in text
        entries = [line for line in text.splitlines() if line and not line.startswith('#')]
        assert len(entries) == 2 and all(line.startswith('../media/') for line in entries)
        local_setlist = library.state()['localSetlist']
        assert local_setlist['ready'] and local_setlist['tracks'] == local_setlist['total'] == 2
        ordered = (playlist.parent / local_setlist['filename']).read_text(encoding='utf-8')
        assert [line for line in ordered.splitlines() if line and not line.startswith('#')] == [
            '../media/' + library.media(key).name for key in ('video:' + track, track)]
        for entry in entries:
            media = (playlist.parent / entry).resolve()
            subprocess.run([str(ffmpeg), '-v', 'error', '-xerror', '-i', str(media), '-f', 'null', '-'],
                           check=True, capture_output=True, timeout=30)
        moved = fixtures / 'Moved library with spaces'
        shutil.copytree(library.root, moved)
        assert all((moved / 'playlists' / entry).is_file() for entry in entries)
        # A simulated user-managed stem file must survive download removal.
        copy = Library(moved, None, ffmpeg.parent)
        copy.initialize()
        media = copy.media(track)
        stems = media.with_name(media.name + '.vdjstems')
        stems.write_bytes(b'User-managed stem preservation fixture')
        assert [item['track'] for item in copy.state()['downloads'] if item['stemsFile']] == [track]
        await copy.delete(track)
        assert stems.is_file() and copy.state()['localPlaylist']['tracks'] == 1
        assert copy.state()['localSetlist']['tracks'] == 1
    print('Local playlist: real AAC/H264 validation and decoding, Unicode metadata, relative paths, relocation and stem preservation passed.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('app', type=Path)
    parser.add_argument('--ffmpeg', type=Path)
    args = parser.parse_args()
    app = args.app.resolve()
    asyncio.run(check(app, (args.ffmpeg or app / 'tools/ffmpeg/bin/ffmpeg').resolve()))
