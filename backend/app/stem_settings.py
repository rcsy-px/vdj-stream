"""Read VirtualDJ's saved stems status and handle an explicit opt-in."""
import csv
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import threading
import xml.etree.ElementTree as ET


_lock = threading.Lock()
_separations = {'Always', 'On-Demand', 'On Demand', 'OnDemand', 'Prepared',
                'Reduced quality', 'Reduced Quality', 'Fully disabled', 'Fully Disabled'}
_manual = re.compile(
    rb"""<stemsSavedStems(?:\s+modified\s*=\s*(["'])(?P<flag>yes|no)\1)?"""
    rb"""\s*>\s*(?P<mode>Manual)\s*</stemsSavedStems\s*>"""
)
_unsupported = 'Could not safely update settings.xml. Set stemsSavedStems to Automatic in VirtualDJ.'
_check_failed = 'Could not verify that VirtualDJ is closed. Close it and retry.'


def _read(path):
    if not path.is_absolute() or path.parent.is_symlink() or path.parent.is_junction():
        raise ValueError
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 4 * 1024**2:
        raise ValueError
    return path.read_bytes(), stat.S_IMODE(info.st_mode)


def _inspect(data, permissions):
    # Never reserialize the user's XML. Only accept simple, literal UTF-8 settings.
    if b'<!DOCTYPE' in data or b'\x00' in data:
        raise ValueError
    xml = data.decode('utf-8-sig')
    declared = re.match(r"""<\?xml\s+[^?]*\bencoding\s*=\s*['"]([^'"]+)""", xml)
    if declared and declared[1].lower() != 'utf-8':
        raise ValueError
    root = ET.fromstring(data)
    if root.tag != 'settings' or len(root.findall('performance')) != 1:
        raise ValueError
    performance = root.find('performance')
    values = {}
    for key in ('stemsSavedStems', 'stemsRealtimeSeparation', 'stemsSavedFolder'):
        nodes = root.findall('.//' + key)
        if nodes and (len(nodes) != 1 or nodes[0] is not performance.find(key) or len(nodes[0])):
            raise ValueError
        values[key] = (performance.findtext(key) or '').strip()
    mode, separation = values['stemsSavedStems'], values['stemsRealtimeSeparation']
    match = _manual.search(data) if mode == 'Manual' and data.count(b'<stemsSavedStems') == 1 else None
    return {
        'mode': mode if mode in ('Automatic', 'Manual') else None,
        'separation': separation if separation in _separations else None,
        'customFolder': bool(values['stemsSavedFolder']),
        'canEnable': match is not None and bool(permissions & stat.S_IWUSR) and sys.platform in ('win32', 'darwin'),
    }, match


_invalid = (OSError, ValueError, LookupError, ET.ParseError)


def read_stem_settings(home):
    """Report only known option values. Process state is checked at opt-in time."""
    if home:
        try:
            return _inspect(*_read(Path(home) / 'settings.xml'))[0]
        except _invalid:
            pass
    return {'mode': None, 'separation': None, 'customFolder': False, 'canEnable': False}


def _require_stopped():
    # Include versioned names and editions, e.g. VirtualDJ8 and VirtualDJ Pro.
    prefix = r'^virtual[ _-]?dj'
    try:
        if sys.platform == 'win32':
            tasklist = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32' / 'tasklist.exe'
            result = subprocess.run([str(tasklist), '/FO', 'CSV', '/NH'], timeout=10,
                                    capture_output=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            rows = list(csv.reader(result.stdout.decode(errors='replace').splitlines(), strict=True))
            if result.returncode or result.stderr or not rows or any(
                len(row) < 2 or not row[1].isdigit() for row in rows
            ):
                raise RuntimeError(_check_failed)
            running = any(re.match(prefix, row[0], re.I) for row in rows)
        elif sys.platform == 'darwin':
            result = subprocess.run(['/usr/bin/pgrep', '-i', prefix], capture_output=True, timeout=10)
            if result.returncode not in (0, 1) or result.stderr or (result.returncode and result.stdout):
                raise RuntimeError(_check_failed)
            running = result.returncode == 0
        else:
            raise RuntimeError(_check_failed)
    except (OSError, subprocess.SubprocessError, csv.Error):
        raise RuntimeError(_check_failed) from None
    if running:
        raise RuntimeError('Close VirtualDJ before enabling automatic saved stems.')


def _save_copy(path, data, suffix):
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='settings.xml.companion-',
                                     suffix=suffix, delete=False) as output:
        copy = Path(output.name)
        try:
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        except OSError:
            output.close()
            copy.unlink(missing_ok=True)
            raise
    return copy


def enable_automatic_stems(home):
    """Enable global automatic saving, preserving the original in a unique backup."""
    if not home:
        raise RuntimeError(_unsupported)
    path = Path(home) / 'settings.xml'
    with _lock:
        try:
            original, permissions = _read(path)
            status, match = _inspect(original, permissions)
            if status['mode'] == 'Automatic':
                return status
            if not status['canEnable']:
                raise RuntimeError(_unsupported)
            _require_stopped()
            edited = original[:match.start('mode')] + b'Automatic' + original[match.end('mode'):]
            if match['flag']:
                edited = edited[:match.start('flag')] + b'yes' + edited[match.end('flag'):]
            else:
                pos = match.start() + len(b'<stemsSavedStems')
                edited = edited[:pos] + b' modified="yes"' + edited[pos:]
            updated, _ = _inspect(edited, permissions)
            if updated['mode'] != 'Automatic':
                raise RuntimeError(_unsupported)
            temporary = _save_copy(path, edited, '.tmp')
            try:
                temporary.chmod(permissions)
                _save_copy(path, original, '.bak')
                _require_stopped()
                if _read(path) != (original, permissions):
                    raise RuntimeError('VirtualDJ settings changed. Close VirtualDJ and retry.')
                os.replace(temporary, path)
            finally:
                temporary.unlink(missing_ok=True)
            return updated
        except _invalid:
            raise RuntimeError(_unsupported) from None
