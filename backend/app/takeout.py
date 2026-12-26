"""Read a single YouTube playlist CSV exported by Google Takeout."""

import csv
import io
import re
import unicodedata


MAX_CSV_BYTES = 256 * 1024
MAX_TRACKS = 500
_VIDEO_ID = re.compile(r'[A-Za-z0-9_-]{11}')
_ID_HEADERS = {
    'videoid', 'idvideo', 'iddevideo', 'iddovideo', 'iddelvideo', 'iddelavideo',
    'videoazonosito', 'identyfikatorfilmu', 'идентификаторвидео', 'idвидео',
    '動画id', '视频id', '影片id', '동영상id', 'معرفالفيديو',
}


def _is_video_header(value: str) -> bool:
    normalized = unicodedata.normalize('NFKD', value.casefold())
    key = ''.join(c for c in normalized if c.isalnum())
    return unicodedata.normalize('NFC', key) in _ID_HEADERS


def parse_takeout(text: str) -> tuple[list[str], int]:
    """Return unique video IDs in export order and the number of skipped rows."""
    if len(text) > MAX_CSV_BYTES or len(text.encode('utf-8')) > MAX_CSV_BYTES:
        raise ValueError('Choose a playlist CSV no larger than 256 KB.')
    if '\x00' in text:
        raise ValueError('Choose a UTF-8 playlist CSV from Google Takeout.')

    reader = csv.reader(io.StringIO(text.removeprefix('\ufeff'), newline=''), strict=True)
    rows = (row for row in reader if any(cell.strip() for cell in row))
    ids = {}
    count = 0
    try:
        # Older exports include a playlist metadata header and a quoted data row.
        for index in range(3):
            row = next(rows, [])
            # In legacy exports the second row holds user-entered playlist metadata.
            columns = row[:1] if index == 1 else row
            column = next((i for i, cell in enumerate(columns) if _is_video_header(cell)), None)
            if column is not None:
                break
        else:
            raise ValueError('Choose an individual Takeout playlist CSV with a Video ID column.')

        for count, row in enumerate(rows, 1):
            if count > MAX_TRACKS:
                raise ValueError('Split the playlist into CSV files of up to 500 tracks each.')
            video_id = row[column].strip() if column < len(row) else ''
            if _VIDEO_ID.fullmatch(video_id):
                ids[video_id] = None
    except csv.Error as exc:
        raise ValueError('Could not read the CSV. Choose the original Google Takeout file.') from exc

    if not ids:
        raise ValueError('No valid YouTube video IDs were found in this playlist.')
    return list(ids), count - len(ids)
