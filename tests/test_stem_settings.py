import subprocess
from types import SimpleNamespace

import pytest

from backend.app import stem_settings as stems


MANUAL = b'<stemsSavedStems modified="yes">Manual</stemsSavedStems>'
DOCUMENT = (
    b'\xef\xbb\xbf<?xml version="1.0" encoding="UTF-8"?>\r\n<settings>\r\n'
    b'<!-- Manual & Automatic -->\r\n<performance>\r\n\t' + MANUAL +
    b'\r\n<stemsRealtimeSeparation>Always</stemsRealtimeSeparation>'
    b'<stemsSavedFolder>/private/music</stemsSavedFolder></performance>\r\n'
    b'<unrelated name="Manual">caf\xc3\xa9 &amp; other</unrelated>\r\n</settings>'
)
UNKNOWN = {'mode': None, 'separation': None, 'customFolder': False, 'canEnable': False}
IDLE = b'"explorer.exe","234","Console","1","123 K"\r\n'


@pytest.fixture
def settings(tmp_path, monkeypatch):
    path = tmp_path / 'settings.xml'
    path.write_bytes(DOCUMENT)
    monkeypatch.setattr(stems, 'sys', SimpleNamespace(platform='win32'))
    monkeypatch.setattr(subprocess, 'run', lambda *a, **kw: subprocess.CompletedProcess(a, 0, IDLE, b''))
    return path


def test_read_is_private_and_never_starts_a_process(settings, monkeypatch):
    monkeypatch.setattr(subprocess, 'run', lambda *a, **kw: pytest.fail('unexpected process'))
    assert stems.read_stem_settings(settings.parent) == {
        'mode': 'Manual', 'separation': 'Always', 'customFolder': True, 'canEnable': True,
    }
    settings.write_bytes(DOCUMENT.replace(b'Manual', b'/private/a').replace(b'Always', b'/private/b'))
    assert stems.read_stem_settings(settings.parent) == {**UNKNOWN, 'customFolder': True}


@pytest.mark.parametrize('attr, expected', [
    (b' modified="yes"', b' modified="yes"'),
    (b" modified = 'no'", b" modified = 'yes'"),
    (b'', b' modified="yes"'),
])
def test_enable_preserves_bytes_and_creates_unique_backup(settings, attr, expected):
    original = DOCUMENT.replace(MANUAL, b'<stemsSavedStems' + attr + b'> Manual \t</stemsSavedStems>')
    updated = DOCUMENT.replace(MANUAL, b'<stemsSavedStems' + expected + b'> Automatic \t</stemsSavedStems>')
    previous = settings.parent / 'settings.xml.companion-earlier.bak'
    previous.write_bytes(b'earlier')
    settings.write_bytes(original)
    result = stems.enable_automatic_stems(settings.parent)
    assert result == {'mode': 'Automatic', 'separation': 'Always', 'customFolder': True, 'canEnable': False}
    assert stems.read_stem_settings(settings.parent) == result
    assert stems.enable_automatic_stems(settings.parent) == result
    assert settings.read_bytes() == updated
    assert {p.read_bytes() for p in settings.parent.glob('*.bak')} == {b'earlier', original}
    assert len(list(settings.parent.iterdir())) == 3


@pytest.mark.parametrize('data', [
    b'<settings>', b'<settings/>', DOCUMENT.replace(b'</settings>', b'<performance/></settings>'),
    DOCUMENT.replace(MANUAL, b''), DOCUMENT.replace(MANUAL, MANUAL * 2),
    DOCUMENT.replace(MANUAL, b'<!--' + MANUAL + b'-->' + MANUAL),
    DOCUMENT.replace(b'Manual', b'FutureMode'), DOCUMENT.replace(b'modified="yes"', b'unknown="yes"'),
    DOCUMENT.replace(b'Manual', b'<![CDATA[Manual]]>'),
    DOCUMENT.replace(b'<settings>', b'<!DOCTYPE settings><settings>'),
    DOCUMENT.replace(b'<performance>', b'<other>').replace(b'</performance>', b'</other>'),
    DOCUMENT.replace(b'UTF-8', b'unknown-encoding'), DOCUMENT.replace(b'UTF-8', b'ISO-8859-1'),
])
def test_uncertain_xml_is_never_rewritten(settings, data):
    settings.write_bytes(data)
    assert not stems.read_stem_settings(settings.parent)['canEnable']
    with pytest.raises(RuntimeError, match='settings.xml'):
        stems.enable_automatic_stems(settings.parent)
    assert settings.read_bytes() == data
    assert list(settings.parent.iterdir()) == [settings]


def test_missing_settings_are_never_created(tmp_path):
    for home in (None, tmp_path):
        assert stems.read_stem_settings(home) == UNKNOWN
        with pytest.raises(RuntimeError):
            stems.enable_automatic_stems(home)
    assert not list(tmp_path.iterdir())


def test_relative_home_never_edits_the_working_directory(settings, monkeypatch):
    monkeypatch.chdir(settings.parent)
    assert stems.read_stem_settings('.') == UNKNOWN
    with pytest.raises(RuntimeError):
        stems.enable_automatic_stems('.')
    assert settings.read_bytes() == DOCUMENT


def test_never_follow_settings_links(settings):
    other = settings.with_name('other.xml')
    settings.rename(other)
    try:
        settings.symlink_to(other)
    except OSError:
        settings.hardlink_to(other)
    assert stems.read_stem_settings(settings.parent) == UNKNOWN
    with pytest.raises(RuntimeError):
        stems.enable_automatic_stems(settings.parent)
    assert other.read_bytes() == DOCUMENT


def test_read_only_file_is_visible_but_cannot_be_replaced(settings):
    settings.chmod(0o400)
    try:
        status = stems.read_stem_settings(settings.parent)
        assert status['mode'] == 'Manual' and not status['canEnable']
        with pytest.raises(RuntimeError):
            stems.enable_automatic_stems(settings.parent)
        assert settings.read_bytes() == DOCUMENT
    finally:
        settings.chmod(0o600)


@pytest.mark.parametrize('platform, code, output, message', [
    ('win32', 0, IDLE + b'"VirtualDJ8.exe","56"\r\n', 'Close VirtualDJ'),
    ('win32', 0, b'"Virtual DJ Pro.exe","56"\r\n', 'Close VirtualDJ'),
    ('win32', 1, IDLE, 'Could not verify'),
    ('win32', 0, b'Unexpected output', 'Could not verify'),
    ('win32', 0, b'', 'Could not verify'),
    ('darwin', 0, b'12\n', 'Close VirtualDJ'),
    ('darwin', 2, b'', 'Could not verify'),
    ('linux', 0, b'', 'settings.xml'),
])
def test_running_or_unknown_state_prevents_changes(settings, monkeypatch, platform, code, output, message):
    monkeypatch.setattr(stems.sys, 'platform', platform)
    monkeypatch.setattr(subprocess, 'run', lambda *a, **kw: subprocess.CompletedProcess(a, code, output, b''))
    with pytest.raises(RuntimeError, match=message):
        stems.enable_automatic_stems(settings.parent)
    assert settings.read_bytes() == DOCUMENT
    assert list(settings.parent.iterdir()) == [settings]


def test_macos_checks_twice(settings, monkeypatch):
    calls = []

    def idle(command, **kwargs):
        calls.append(command[0])
        return subprocess.CompletedProcess(command, 1, b'', b'')

    monkeypatch.setattr(stems.sys, 'platform', 'darwin')
    monkeypatch.setattr(subprocess, 'run', idle)
    assert stems.enable_automatic_stems(settings.parent)['mode'] == 'Automatic'
    assert calls == ['/usr/bin/pgrep'] * 2


@pytest.mark.parametrize('failure', ['write', 'process', 'replace'])
def test_io_failures_leave_original_and_hide_paths(settings, monkeypatch, failure):
    def fail(*args, **kwargs):
        raise OSError('private-path')

    if failure == 'write':
        monkeypatch.setattr(stems.os, 'fsync', fail)
    elif failure == 'process':
        monkeypatch.setattr(subprocess, 'run', fail)
    else:
        monkeypatch.setattr(stems.os, 'replace', fail)
    with pytest.raises(RuntimeError) as error:
        stems.enable_automatic_stems(settings.parent)
    assert 'private-path' not in str(error.value)
    assert settings.read_bytes() == DOCUMENT
    assert not list(settings.parent.glob('*.tmp'))


@pytest.mark.parametrize('restart', [True, False])
def test_last_moment_restart_or_edit_aborts(settings, monkeypatch, restart):
    def recheck(*args, **kwargs):
        output = IDLE
        if list(settings.parent.glob('*.bak')):
            if restart:
                output += b'"virtualdj.exe","45"\r\n'
            else:
                settings.write_bytes(b'new contents')
        return subprocess.CompletedProcess(args, 0, output, b'')

    monkeypatch.setattr(subprocess, 'run', recheck)
    with pytest.raises(RuntimeError, match='Close VirtualDJ|settings changed'):
        stems.enable_automatic_stems(settings.parent)
    assert settings.read_bytes() == (DOCUMENT if restart else b'new contents')
    assert not list(settings.parent.glob('*.tmp'))
