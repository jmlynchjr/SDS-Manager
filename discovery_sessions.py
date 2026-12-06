# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE.
"""Discovery sessions: the scanner's discvery.cfg (v0.1.42).

The scanner spells the file discvery.cfg. Each Trunk Discovery session is one TrunkDiscovery record; the layout
below is the one in a real SDS100 file (firmware 1.26.01, written by the scanner itself):

    TrunkDiscovery <reserved> GV 2 All On 30 Greenville County Palmetto 800 <blank> P25Standard <blank>
                   Greenville County Simulcast 0 On

Positions (1-based, after the record keyword) agree with the order of the remote command GLT,TRN_DISCOV
(Name, Delay, Logging, CompareDB, Duration, ... TimeOutTimer, AutoStore), with the Favorites List, system,
system type and site between them. The two blank positions are kept exactly as they are.

ConventionalDiscovery records are kept exactly as they are and can't be edited yet: no real one has been seen,
so their field positions aren't confirmed. Every other line of the file is kept byte for byte.
"""
import re

FILE_NAME = 'discvery.cfg'                 # sic: the scanner's own spelling
KEY = 'BCDx36HP/' + FILE_NAME
TRUNK = 'TrunkDiscovery'
CONVENTIONAL = 'ConventionalDiscovery'
HEADER_KINDS = ('TargetModel', 'FormatVersion')

# Positions in a TrunkDiscovery record (index into the split line; 0 is the keyword).
P_RESERVED, P_NAME, P_DELAY, P_LOGGING, P_COMPARE, P_DURATION = 1, 2, 3, 4, 5, 6
P_LIST, P_SYSTEM, P_BLANK_9, P_TYPE, P_BLANK_11, P_SITE, P_TIMEOUT, P_AUTOSTORE = 7, 8, 9, 10, 11, 12, 13, 14
TRUNK_LENGTH = 15                          # keyword + 14 fields

DELAYS = ('30', '10', '5', '4', '3', '2', '1', '0', '-5', '-10')     # as the scanner's other Delay settings
LOGGING = ('All', 'New')
ONOFF = ('Off', 'On')
DURATION_MAX = 240                         # seconds; range not confirmed (the real file has 30)
TIMEOUT_MAX = 240                          # seconds, 0 = off; range not confirmed (the real file has 0)
NAME_MAX = 16                              # conservative; the real file has "GV"
TRUNK_TYPES = ('P25Standard', 'P25OneFrequency', 'Motorola', 'Edacs', 'Ltr', 'MotoTrbo', 'DmrOneFrequency', 'Nxdn')

FIELD_LABELS = {P_NAME: 'Name', P_DELAY: 'Delay', P_LOGGING: 'Logging', P_COMPARE: 'Compare to database',
                P_DURATION: 'Record duration', P_LIST: 'Favorites List', P_SYSTEM: 'System',
                P_TYPE: 'System type', P_SITE: 'Site', P_TIMEOUT: 'Time-out timer', P_AUTOSTORE: 'Auto store'}
EDITABLE = (P_NAME, P_DELAY, P_LOGGING, P_COMPARE, P_DURATION, P_LIST, P_SYSTEM, P_TYPE, P_SITE, P_TIMEOUT,
            P_AUTOSTORE)
_INT = re.compile(r'0|[1-9][0-9]*')


class DiscoveryFile:
    """The file as lines. Each line is [fields] (split on tabs); line endings and every untouched line are kept."""

    def __init__(self, raw):
        if not isinstance(raw, (bytes, bytearray)):
            raise ValueError('discvery.cfg must be read as bytes')
        if len(raw) > 1_000_000:
            raise ValueError('discvery.cfg is larger than expected (over 1 MB)')
        if b'\x00' in raw:
            raise ValueError('discvery.cfg holds binary data')
        self.raw = bytes(raw)
        text = self.raw.decode('cp1252')
        self.newline = '\r\n' if '\r\n' in text else '\n'
        self.final_newline = text.endswith(self.newline) or text == ''
        body = text[:-len(self.newline)] if text.endswith(self.newline) else text
        self.lines = [line.split('\t') for line in body.split(self.newline)] if body else []
        kinds = [line[0] for line in self.lines if line and line[0]]
        if not kinds or kinds[0] != 'TargetModel':
            raise ValueError('discvery.cfg does not start with TargetModel')
        for fields in self.lines:
            if fields and fields[0] == TRUNK and len(fields) != TRUNK_LENGTH:
                raise ValueError(f'a TrunkDiscovery record has {len(fields) - 1} fields; {TRUNK_LENGTH - 1} expected')

    # ---- reading
    def sessions(self):
        """[{'index': line number, 'kind': 'trunk'|'conventional', 'fields': [...], 'name': ...}] in file order."""
        out = []
        for i, fields in enumerate(self.lines):
            if fields and fields[0] == TRUNK:
                out.append({'index': i, 'kind': 'trunk', 'fields': list(fields), 'name': fields[P_NAME]})
            elif fields and fields[0] == CONVENTIONAL:
                out.append({'index': i, 'kind': 'conventional', 'fields': list(fields),
                            'name': fields[2] if len(fields) > 2 else ''})
        return out

    def to_bytes(self):
        text = self.newline.join('\t'.join(fields) for fields in self.lines)
        if self.lines and self.final_newline:
            text += self.newline
        return text.encode('cp1252')

    # ---- editing (in memory; save with to_bytes())
    def replace_trunk_sessions(self, trunk_rows):
        """Put trunk_rows (lists of fields) in place of the file's TrunkDiscovery records: the first ones where the
        old ones were, any extra after the last session (or at the end). Other lines stay where they are."""
        rows = [list(r) for r in trunk_rows]
        positions = [i for i, f in enumerate(self.lines) if f and f[0] == TRUNK]
        others = [f for f in self.lines if not (f and f[0] == TRUNK)]
        if positions:
            insert_at = positions[0]                           # no session line comes before the first one
        else:
            last_session = max((i for i, f in enumerate(others) if f and f[0] == CONVENTIONAL), default=None)
            insert_at = last_session + 1 if last_session is not None else len(others)
            while insert_at > 0 and others[insert_at - 1] == ['']:
                insert_at -= 1                                     # before trailing blank lines
        self.lines = others[:insert_at] + rows + others[insert_at:]


def new_trunk_row(name, list_name, system, system_type, site, template=None):
    """A new TrunkDiscovery record. Settings come from template (another session) when there is one, otherwise
    from the real session: Delay 2, Logging All, Compare to database On, Record duration 30, Time-out 0,
    Auto store On. The blank and reserved positions are always blank."""
    row = list(template) if template else [TRUNK, '', '', '2', 'All', 'On', '30', '', '', '', '', '', '', '0', 'On']
    row[0], row[P_RESERVED], row[P_BLANK_9], row[P_BLANK_11] = TRUNK, '', '', ''
    row[P_NAME], row[P_LIST], row[P_SYSTEM], row[P_TYPE], row[P_SITE] = name, list_name, system, system_type, site
    return row


# ---- the configuration's Favorites Lists: which systems and sites a session can use
def trunk_systems(hpd_raw):
    """[(system name, system type, [site names])] of the trunked systems in a Favorites List file."""
    text = hpd_raw.decode('utf-8-sig') if hpd_raw.startswith(b'\xef\xbb\xbf') else hpd_raw.decode('cp1252')
    out = []
    current = None
    for line in text.splitlines():
        fields = line.split('\t')
        kind = fields[0].strip()
        if kind == 'Trunk':
            current = (fields[3] if len(fields) > 3 else '', fields[6] if len(fields) > 6 else '', [])
            out.append(current)
        elif kind == 'Conventional':
            current = None
        elif kind == 'Site' and current is not None and len(fields) > 3:
            current[2].append(fields[3])
    return out


def choices_from_configuration(folder):
    """{list name: {system name: (type, [sites])}} from the saved configuration's Favorites Lists."""
    from pathlib import Path
    from flist_settings import read_lists
    root = Path(folder) / 'BCDx36HP' / 'favorites_lists'
    index = root / 'f_list.cfg'
    out = {}
    if not index.is_file():
        return out
    for entry in read_lists(index.read_bytes()):
        path = root / entry['filename']
        if not entry['filename'] or '/' in entry['filename'] or not path.is_file() or path.is_symlink():
            continue
        systems = {}
        for name, kind, sites in trunk_systems(path.read_bytes()):
            systems.setdefault(name, (kind, sites))
        out[entry['name']] = systems
    return out


# ---- checking
def _text_ok(value, limit):
    return (isinstance(value, str) and 0 < len(value) <= limit and value == value.strip()
            and all(' ' <= c <= '~' for c in value))


def field_problem(position, value):
    """None when value is allowed at position of a TrunkDiscovery record, else why not."""
    if not isinstance(value, str) or any(c in value for c in '\t\r\n\x00'):
        return 'contains a tab or line break'
    if position == P_NAME:
        return None if _text_ok(value, NAME_MAX) else f'needs 1–{NAME_MAX} plain characters (letters, digits, spaces)'
    if position == P_DELAY:
        return None if value in DELAYS else 'must be one of ' + ', '.join(DELAYS)
    if position == P_LOGGING:
        return None if value in LOGGING else 'must be All or New'
    if position in (P_COMPARE, P_AUTOSTORE):
        return None if value in ONOFF else 'must be On or Off'
    if position == P_DURATION:
        return None if _INT.fullmatch(value) and 1 <= int(value) <= DURATION_MAX else \
            f'must be 1–{DURATION_MAX} seconds'
    if position == P_TIMEOUT:
        return None if _INT.fullmatch(value) and int(value) <= TIMEOUT_MAX else \
            f'must be 0–{TIMEOUT_MAX} seconds (0 = off)'
    if position in (P_LIST, P_SYSTEM, P_SITE):
        return None if _text_ok(value, 64) else 'needs a name of 1–64 characters'
    if position == P_TYPE:
        return None if value in TRUNK_TYPES else 'is not a trunked system type'
    if position in (P_RESERVED, P_BLANK_9, P_BLANK_11):
        return None if value == '' else 'must stay blank'
    return 'is not a field of a Trunk Discovery session'


def session_problems(fields, choices=None):
    """Reasons a TrunkDiscovery record can't be saved; [] when it can. choices (from choices_from_configuration)
    also checks that its Favorites List, system and site exist and that the system type matches."""
    if len(fields) != TRUNK_LENGTH or fields[0] != TRUNK:
        return ['the record does not have the Trunk Discovery layout']
    name = fields[P_NAME] or '(no name)'
    problems = [f'{name}: {FIELD_LABELS.get(p, "position %d" % p)} {why}'
                for p in range(1, TRUNK_LENGTH) for why in [field_problem(p, fields[p])] if why]
    if choices is not None and not problems:
        systems = choices.get(fields[P_LIST])
        if systems is None:
            problems.append(f'{name}: the Favorites List "{fields[P_LIST]}" is not in this configuration')
        elif fields[P_SYSTEM] not in systems:
            problems.append(f'{name}: "{fields[P_LIST]}" has no trunked system "{fields[P_SYSTEM]}"')
        else:
            kind, sites = systems[fields[P_SYSTEM]]
            if kind != fields[P_TYPE]:
                problems.append(f'{name}: {fields[P_SYSTEM]} is {kind}, not {fields[P_TYPE]}')
            if fields[P_SITE] not in sites:
                problems.append(f'{name}: {fields[P_SYSTEM]} has no site "{fields[P_SITE]}"')
    return problems


def file_problems(discovery, choices=None, unchanged=()):
    """Every reason the file can't be saved. Sessions in unchanged (records exactly as they were read) are only
    checked for layout, so a session that points at a list since renamed doesn't stop other changes."""
    problems = []
    seen = {}
    for s in discovery.sessions():
        if s['kind'] != 'trunk':
            continue                                   # Conventional sessions are kept as they are
        key = s['name'].casefold()
        if key in seen:
            problems.append(f'Two Trunk Discovery sessions are named "{s["name"]}"; the scanner starts them by name')
        seen[key] = True
        check = None if tuple(s['fields']) in unchanged else choices
        problems.extend(session_problems(s['fields'], check))
    return problems


def assess_discovery_replacement(original, proposed):
    """(valid, detail, counts) for Export to Scanner: only TrunkDiscovery records may differ, each must be a valid
    session, and every other line (Conventional sessions included) must be exactly as on the scanner."""
    try:
        before, after = DiscoveryFile(original), DiscoveryFile(proposed)
    except (ValueError, UnicodeError) as exc:
        return False, 'Invalid discvery.cfg: ' + str(exc), {}
    if (before.newline, before.final_newline) != (after.newline, after.final_newline):
        return False, 'discvery.cfg line endings changed', {}
    others = lambda d: [f for f in d.lines if not (f and f[0] == TRUNK)]
    if others(before) != others(after):
        return False, 'discvery.cfg lines other than Trunk Discovery sessions changed', {}
    old = [tuple(s['fields']) for s in before.sessions() if s['kind'] == 'trunk']
    unchanged = set(old)
    problems = file_problems(after, None, unchanged)
    if problems:
        return False, problems[0], {}
    new = [tuple(s['fields']) for s in after.sessions() if s['kind'] == 'trunk']
    if old == new:
        return False, 'discvery.cfg has no changes', {}
    old_names = {f[P_NAME].casefold(): f for f in old}
    new_names = {f[P_NAME].casefold(): f for f in new}
    added = sum(1 for k in new_names if k not in old_names)
    deleted = sum(1 for k in old_names if k not in new_names)
    edited = sum(1 for k in new_names if k in old_names and new_names[k] != old_names[k])
    return True, f'Discovery sessions: {edited} changed, {added} added, {deleted} removed', \
        {'field_edits': edited, 'added': added, 'deleted': deleted}


def describe_changes(original, proposed):
    """Lines for the review question: what changes in which session."""
    old = {s['name']: s['fields'] for s in DiscoveryFile(original).sessions() if s['kind'] == 'trunk'}
    new = {s['name']: s['fields'] for s in DiscoveryFile(proposed).sessions() if s['kind'] == 'trunk'}
    lines = []
    for name, fields in new.items():
        if name not in old:
            lines.append(f'New session {name}: {fields[P_SYSTEM]} › {fields[P_SITE]} (list {fields[P_LIST]})')
            continue
        for p in EDITABLE:
            if p != P_NAME and fields[p] != old[name][p]:
                lines.append(f'{name}: {FIELD_LABELS[p]} {old[name][p] or "(blank)"} → {fields[p] or "(blank)"}')
    for name in old:
        if name not in new:
            lines.append(f'Remove session {name}')
    return lines


def save_to_configuration(folder, payload):
    """Write discvery.cfg into a saved local configuration (adds it to the manifest when it is new there)."""
    import json
    from pathlib import Path
    from scanner_configurations import library_path, verify_configuration, _commit_files
    root = Path(folder).resolve()
    if root.parent != library_path().resolve() or Path(folder).is_symlink():
        raise ValueError('Not a local configuration')
    manifest = json.loads((root / 'configuration.json').read_text(encoding='utf-8'))
    verify_configuration(root, manifest)
    target = root / KEY
    if target.is_symlink():
        raise ValueError('discvery.cfg in the configuration is unsafe')
    DiscoveryFile(payload)                                   # must still read back
    if target.is_file() and target.read_bytes() == payload:
        return False
    _commit_files(root, manifest, {KEY: bytes(payload)})
    return True
