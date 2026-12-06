import csv
from pathlib import Path
import shutil
import tempfile
import unittest

from scripts.audit_assets import ROOT as ASSETS, audit
from scripts.validate_skills import ROOT, validate


class TestSkills(unittest.TestCase):
    def test_seven_modules(self):
        self.assertEqual(validate(), 7)

    def test_version_drift_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'repo'
            shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns('.git', '__pycache__'))
            path = root / 'xiaoleng-industrial-video' / 'ENGINE_VERSION.txt'
            path.write_text('0.0.0\n')
            with self.assertRaisesRegex(ValueError, 'version mismatch'):
                validate(root)


class TestAssets(unittest.TestCase):
    def test_provenance_and_catalog(self):
        out = audit()
        self.assertEqual(out['originals'], 52)
        self.assertEqual(out['originals'] - out['unique'], 6)
        self.assertEqual(out['character'], 8)

    def test_quality_registers_cover_current_production_assets(self):
        quality = ASSETS / 'assets' / 'asset_quality.csv'
        with quality.open(encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 31)
        self.assertEqual(len({r['asset_id'] for r in rows}), 31)
        self.assertTrue(all(int(r['source_width']) > 0 and int(r['source_height']) > 0 for r in rows))
        characters = ASSETS / 'assets' / 'character_quality.csv'
        with characters.open(encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 8)
        self.assertEqual({r['character_id'] for r in rows},
                         {'mascot_01','mascot_02','mascot_03','mascot_04',
                          'mascot_05','mascot_06','mascot_07','mascot_08'})

    def test_quarantined_image_cannot_be_selected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'assets-module'
            shutil.copytree(ASSETS, root)
            path = root / 'assets' / 'devices_registry.csv'
            with path.open(encoding='utf-8', newline='') as f:
                reader = csv.DictReader(f)
                fields, rows = reader.fieldnames, list(reader)
            rows[0].update(status='available', file_path='assets/quarantine/cloud.png')
            with path.open('w', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, 'Invalid devices asset'):
                audit(root)
