# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE.
"""Discovery sessions (v0.1.42): the owner's real discvery.cfg (SDS100, firmware 1.26.01), editing it without
changing anything else, the checks for Export to Scanner, and the file's spelling in imports. Nothing is written
outside temporary folders."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import discovery_sessions as ds

REAL = (b'TargetModel\tBCDx36HP\r\nFormatVersion\t1.00\r\n'
        b'TrunkDiscovery\t\tGV\t2\tAll\tOn\t30\tGreenville County\tPalmetto 800\t\tP25Standard\t\t'
        b'Greenville County Simulcast\t0\tOn\r\n')
CONVENTIONAL = b'ConventionalDiscovery\t\tAir\t118000000\t137000000\tAM\t25000\t2\tAll\tOn\t30\t0\tOn\r\n'
CHOICES = {'Greenville County': {'Palmetto 800': ('P25Standard', ['Greenville County Simulcast', 'Spartanburg'])},
           'Military': {}}


def sessions(raw):
    return [s['fields'] for s in ds.DiscoveryFile(raw).sessions() if s['kind'] == 'trunk']


class ReadAndWrite(unittest.TestCase):
    def test_real_file(self):
        f = ds.DiscoveryFile(REAL)
        (s,) = f.sessions()
        self.assertEqual((s['kind'], s['name']), ('trunk', 'GV'))
        fields = s['fields']
        self.assertEqual((fields[ds.P_DELAY], fields[ds.P_LOGGING], fields[ds.P_COMPARE], fields[ds.P_DURATION]),
                         ('2', 'All', 'On', '30'))
        self.assertEqual((fields[ds.P_LIST], fields[ds.P_SYSTEM], fields[ds.P_TYPE], fields[ds.P_SITE]),
                         ('Greenville County', 'Palmetto 800', 'P25Standard', 'Greenville County Simulcast'))
        self.assertEqual((fields[ds.P_TIMEOUT], fields[ds.P_AUTOSTORE]), ('0', 'On'))
        self.assertEqual(f.to_bytes(), REAL)                              # read and written back unchanged
        self.assertEqual(ds.session_problems(fields, CHOICES), [])

    def test_edit_add_delete_keep_other_lines(self):
        raw = REAL + CONVENTIONAL
        f = ds.DiscoveryFile(raw)
        gv = sessions(raw)[0]
        gv[ds.P_DELAY] = '5'
        new = ds.new_trunk_row('North', 'Greenville County', 'Palmetto 800', 'P25Standard', 'Spartanburg', gv)
        f.replace_trunk_sessions([gv, new])
        out = f.to_bytes()
        lines = out.split(b'\r\n')
        self.assertEqual(lines[:2], REAL.split(b'\r\n')[:2])
        self.assertTrue(lines[2].startswith(b'TrunkDiscovery\t\tGV\t5\t'))
        self.assertTrue(lines[3].startswith(b'TrunkDiscovery\t\tNorth\t5\t'))    # settings from the template
        self.assertEqual(lines[4] + b'\r\n', CONVENTIONAL)                      # kept, byte for byte
        self.assertTrue(out.endswith(b'\r\n'))
        f.replace_trunk_sessions([])
        self.assertEqual(f.to_bytes(), REAL.split(b'TrunkDiscovery')[0] + CONVENTIONAL)

    def test_first_session_in_an_empty_file(self):
        f = ds.DiscoveryFile(b'TargetModel\tBCDx36HP\r\nFormatVersion\t1.00\r\n')
        f.replace_trunk_sessions([ds.new_trunk_row('GV', 'Greenville County', 'Palmetto 800', 'P25Standard',
                                                   'Greenville County Simulcast')])
        self.assertEqual(f.to_bytes(), REAL)          # the defaults are the real session's settings

    def test_bad_files(self):
        for raw in (b'', b'Nothing\r\n', b'TargetModel\tBCDx36HP\r\nTrunkDiscovery\tx\r\n', b'Target\x00'):
            with self.assertRaises(ValueError):
                ds.DiscoveryFile(raw)


class Checks(unittest.TestCase):
    def row(self, **changes):
        fields = sessions(REAL)[0]
        for position, value in changes.items():
            fields[getattr(ds, position)] = value
        return fields

    def test_fields(self):
        for position, value in (('P_NAME', ''), ('P_NAME', 'x' * 17), ('P_DELAY', '7'), ('P_LOGGING', 'Some'),
                                ('P_COMPARE', 'Yes'), ('P_DURATION', '0'), ('P_DURATION', '241'),
                                ('P_TIMEOUT', '-1'), ('P_AUTOSTORE', ''), ('P_TYPE', 'Conventional'),
                                ('P_BLANK_9', 'x'), ('P_NAME', 'a\tb')):
            self.assertTrue(ds.session_problems(self.row(**{position: value})), (position, value))
        self.assertEqual(ds.session_problems(self.row(P_DELAY='-10', P_LOGGING='New', P_TIMEOUT='240')), [])

    def test_against_the_lists(self):
        self.assertIn('not in this configuration', ds.session_problems(self.row(P_LIST='Gone'), CHOICES)[0])
        self.assertIn('no trunked system', ds.session_problems(self.row(P_LIST='Military'), CHOICES)[0])
        self.assertIn('no site', ds.session_problems(self.row(P_SITE='Moon'), CHOICES)[0])
        self.assertIn('not Motorola', ds.session_problems(self.row(P_TYPE='Motorola'), CHOICES)[0])

    def test_unchanged_session_is_not_checked_against_lists(self):
        f = ds.DiscoveryFile(REAL)
        old = sessions(REAL)[0]
        self.assertTrue(ds.file_problems(f, {}))                                  # its list is gone ...
        self.assertEqual(ds.file_problems(f, {}, {tuple(old)}), [])               # ... but it wasn't changed

    def test_duplicate_names(self):
        f = ds.DiscoveryFile(REAL)
        gv = sessions(REAL)[0]
        f.replace_trunk_sessions([gv, self.row(P_NAME='gv')])
        self.assertIn('named', ds.file_problems(f, CHOICES)[0])


class Export(unittest.TestCase):
    def test_assess(self):
        f = ds.DiscoveryFile(REAL + CONVENTIONAL)
        gv = sessions(REAL)[0]
        gv[ds.P_SITE] = 'Spartanburg'
        f.replace_trunk_sessions([gv, ds.new_trunk_row('North', 'Greenville County', 'Palmetto 800', 'P25Standard',
                                                       'Greenville County Simulcast', gv)])
        valid, detail, counts = ds.assess_discovery_replacement(REAL + CONVENTIONAL, f.to_bytes())
        self.assertTrue(valid, detail)
        self.assertEqual(counts, {'field_edits': 1, 'added': 1, 'deleted': 0})
        self.assertIn('GV: Site Greenville County Simulcast → Spartanburg',
                      ds.describe_changes(REAL + CONVENTIONAL, f.to_bytes()))

    def test_refused(self):
        same = ds.assess_discovery_replacement(REAL, REAL)
        self.assertFalse(same[0])
        conventional = ds.assess_discovery_replacement(REAL + CONVENTIONAL, REAL + CONVENTIONAL.replace(b'Air', b'Sky'))
        self.assertFalse(conventional[0])
        self.assertIn('other than', conventional[1])
        endings = ds.assess_discovery_replacement(REAL, REAL.replace(b'\r\n', b'\n').replace(b'GV', b'GW'))
        self.assertFalse(endings[0])
        bad = ds.assess_discovery_replacement(REAL, REAL.replace(b'\t2\tAll', b'\t7\tAll'))
        self.assertFalse(bad[0])
        self.assertIn('Delay', bad[1])

    def test_first_write_accepts_discovery(self):
        import scanner_first_write as fw
        self.assertIn(ds.FILE_NAME, ('profile.cfg', fw.INDEX_FILE, fw.DISCOVERY_FILE))
        import scanner_configurations as sc
        self.assertIn('discvery.cfg', sc.CONFIG_FILES)
        self.assertNotIn('discovery.cfg', sc.CONFIG_FILES)
        import config_compare
        self.assertEqual(config_compare.OTHER_FILES, ('discvery.cfg',))


class Configuration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.library = Path(self.tmp.name) / 'scanner-configurations'
        self.folder = self.library / 'Mine'
        lists = self.folder / 'BCDx36HP' / 'favorites_lists'
        lists.mkdir(parents=True)
        hpd = ('TargetModel\tBCDx36HP\r\nFormatVersion\t1.00\r\n'
               'Trunk\t\t\tPalmetto 800\tOff\t\tP25Standard\r\n'
               'Site\t\t\tGreenville County Simulcast\tOff\r\nT-Group\t\t\tFire\r\n'
               'Site\t\t\tSpartanburg\tOff\r\n'
               'Conventional\t\t\tWeather\tOff\r\nC-Group\t\t\tNOAA\r\n').encode('cp1252')
        (lists / 'f_000001.hpd').write_bytes(hpd)
        row = ['F-List', 'Greenville County', 'f_000001.hpd', 'On', 'On', '0'] + ['Off'] * 111 + ['']
        (lists / 'f_list.cfg').write_bytes(('TargetModel\tBCDx36HP\r\nFormatVersion\t1.00\r\n'
                                            + '\t'.join(row) + '\r\n').encode('cp1252'))
        files = {}
        for path in sorted(self.folder.rglob('*')):
            if path.is_file():
                data = path.read_bytes()
                files[path.relative_to(self.folder).as_posix()] = {'size': len(data),
                                                                    'sha256': hashlib.sha256(data).hexdigest()}
        (self.folder / 'configuration.json').write_text(json.dumps(
            {'format': 'sds100-configuration-snapshot-v1', 'name': 'Mine', 'files': files}), encoding='utf-8')

    def tearDown(self):
        self.tmp.cleanup()

    def test_choices_and_save(self):
        choices = ds.choices_from_configuration(self.folder)
        self.assertEqual(choices, {'Greenville County': {
            'Palmetto 800': ('P25Standard', ['Greenville County Simulcast', 'Spartanburg'])}})
        with patch('scanner_configurations.library_path', return_value=self.library):
            self.assertTrue(ds.save_to_configuration(self.folder, REAL))          # added to the manifest
            manifest = json.loads((self.folder / 'configuration.json').read_text(encoding='utf-8'))
            self.assertIn(ds.KEY, manifest['files'])
            self.assertFalse(ds.save_to_configuration(self.folder, REAL))         # nothing to change
            import scanner_configurations as sc
            self.assertTrue(sc.verify_configuration(self.folder))
            with self.assertRaises(ValueError):
                ds.save_to_configuration(Path(self.tmp.name), REAL)              # not a configuration


class Window(unittest.TestCase):
    """The window builds on the Qt stub, and Save writes what its rows hold (rows read back as plain lists)."""

    def test_build_and_save(self):
        import qt_stub
        with qt_stub.installed(forget=('discovery_dialog',)):
            import discovery_dialog as dd
        from unittest.mock import MagicMock
        dd.DiscoverySessionsDialog._get_child_mock = lambda _self, **kw: MagicMock(**kw)
        if True:
            with patch.object(ds, 'choices_from_configuration', return_value=CHOICES):
                dialog = dd.DiscoverySessionsDialog(None, Path('/nowhere'), 'Mine', REAL + CONVENTIONAL)
            self.assertEqual([r['kind'] for r in dialog.rows], ['trunk', 'conventional'])
            gv = sessions(REAL)[0]
            gv[ds.P_SITE] = 'Spartanburg'
            dialog.collect_row = lambda entry: gv if entry['kind'] == 'trunk' else list(entry['fields'])
            payload, problems = dialog.proposed()
            self.assertEqual(problems, [])
            self.assertIn(b'\tSpartanburg\t', payload)
            self.assertTrue(payload.endswith(CONVENTIONAL))
            dd.QMessageBox.question.return_value = dd.QMessageBox.StandardButton.Yes
            with patch.object(ds, 'save_to_configuration') as save:
                dialog.save()
            save.assert_called_once_with(Path('/nowhere'), payload)
            self.assertTrue(dialog.saved)


class ExportToScanner(unittest.TestCase):
    """Export to Scanner writes a changed discvery.cfg after a backup, and refuses one it can't check."""

    def setUp(self):
        from test_first_scanner_write import FirstWriteTests, setUpModule, tearDownModule
        setUpModule()
        self.addCleanup(tearDownModule)
        self.h = FirstWriteTests('test_sds150_accepted')
        self.h.setUp()
        self.addCleanup(self.h.doCleanups)
        self.h.local_file.write_bytes(self.h.original)            # only the sessions differ
        (self.h.scanner / ds.FILE_NAME).write_bytes(REAL)

    def write_local(self, raw):
        (self.h.local / ds.FILE_NAME).write_bytes(raw)
        self.h._refresh_manifest()

    def test_written_after_backup(self):
        import scanner_first_write as writer
        changed = REAL.replace(b'\t2\tAll', b'\t5\tNew')
        self.write_local(changed)
        eligible, reason = writer.first_write_eligibility(self.h.local_config, self.h.scanner)
        self.assertTrue(eligible, reason)
        self.assertIn('Discovery sessions, 1 changed', reason)
        result = writer.execute_first_write(self.h.local_config, self.h.scanner)
        self.assertEqual((self.h.scanner / ds.FILE_NAME).read_bytes(), changed)
        self.assertEqual((Path(result['backup']) / 'BCDx36HP' / ds.FILE_NAME).read_bytes(), REAL)

    def test_refused_without_writing(self):
        import scanner_first_write as writer
        self.write_local(REAL + CONVENTIONAL)                     # a line it can't check
        with self.assertRaisesRegex(ValueError, 'Unsupported Discovery session change'):
            writer.prepare_first_write(self.h.local_config, self.h.scanner)
        self.assertEqual((self.h.scanner / ds.FILE_NAME).read_bytes(), REAL)


if __name__ == '__main__':
    unittest.main()
