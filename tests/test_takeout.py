import pytest

from backend.app.takeout import MAX_CSV_BYTES, parse_takeout


def test_takeout_preserves_order_case_and_reports_skipped_rows():
    text = (
        '\ufeff"Video Id","Time Added"\r\n'
        '"b_BcDeF-123",2025-01-01 11:30:59 UTC\r\n'
        '\r\n'
        'b_BcDeF-123,2025-02-01 01:05:11 UTC\r\n'
        'B_BcDeF-123,2025-01-02 12:45:00 UTC\r\n'
        ',2025-01-02 12:46:00 UTC\r\n'
        'https://youtu.be/01234567890,\r\n'
        'a1234567890,\r\n'
        'bad/id12345,\r\n'
    )
    assert parse_takeout(text) == (['b_BcDeF-123', 'B_BcDeF-123', 'a1234567890'], 4)


def test_legacy_takeout_ignores_metadata_even_with_quoted_newlines():
    text = (
        'Playlist ID,Channel ID,Time Created,Time Updated,Title,Description,Visibility\n'
        'PLsomePlaylist,UCsomeChannel,,,"Video ID","Note, with comma\n01234567890",Private\n\n'
        'Video ID,Time Added\n'
        'a1-b23_c456,2024-06-02 08:02:09 UTC\n'
    )
    assert parse_takeout(text) == (['a1-b23_c456'], 0)


@pytest.mark.parametrize('header', [
    'Video ID,Playlist Video Creation Timestamp', 'Videóazonosító,Hozzáadás ideje',
    'Video-ID,Hinzugefügt am', 'ID de vídeo,Fecha de adición', '動画 ID,追加日時', '동영상 ID,추가 시간',
])
def test_takeout_recognizes_export_headers(header):
    assert parse_takeout(f'{header}\n01234567890,2023-07-17T17:52:49+00:00') == (['01234567890'], 0)


def test_takeout_uses_video_id_column_and_skips_short_rows():
    text = ('Time Added,Videóazonosító,Title\n'
            '2026-12-19,abcdefghijk,First\n'
            '12345678901\n'
            '2026-12-20,ZYXWVUTSRQP,Second\n')
    assert parse_takeout(text) == (['abcdefghijk', 'ZYXWVUTSRQP'], 1)


@pytest.mark.parametrize('text', [
    '', 'Playlist ID,Title\nabcdefghijk,My playlist', 'Video ID,Time Added\n',
    'Video ID,Time Added\ninvalid,\n', 'Video ID,Time Added\nabcdefghijk,"unclosed',
    'Video ID,Time Added\nabcdefghijk,\x00',
])
def test_takeout_rejects_empty_unrelated_or_invalid_files(text):
    with pytest.raises(ValueError):
        parse_takeout(text)


def test_takeout_checks_utf8_size_in_bytes():
    with pytest.raises(ValueError, match='256 KB'):
        parse_takeout('Video ID\nabcdefghijk\n' + 'é' * (MAX_CSV_BYTES // 2))


def test_takeout_limits_rows_before_deduplication_or_filtering():
    text = 'Video ID,Time Added\n' + 'abcdefghijk,\n\n' * 500
    assert parse_takeout(text) == (['abcdefghijk'], 499)
    with pytest.raises(ValueError, match='500'):
        parse_takeout(text + 'invalid,\n')
