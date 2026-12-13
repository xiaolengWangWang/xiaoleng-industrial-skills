import csv
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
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
        self.assertEqual(out['originals'], 85)
        self.assertEqual(out['files'], 85)
        self.assertEqual(out['unique'], 82)
        self.assertEqual(out['device'], 65)
        self.assertEqual(out['hd_1024'], 65)
        self.assertEqual(out.get('legacy', 0), 0)
        self.assertEqual(out['background'], 4)
        self.assertEqual(out['character'], 12)
        self.assertEqual(out['quarantine'], 4)
        self.assertEqual(out['aliases'], 3)

    def test_production_images_match_declared_archives(self):
        with (ASSETS / 'assets' / 'asset_provenance.csv').open(encoding='utf-8', newline='') as file:
            sources = [row for row in csv.DictReader(file) if row['category'] != 'quarantine']
        self.assertEqual(len(sources), 81)
        for row in sources:
            self.assertTrue(row['original_path'].startswith((
                'imports/v10.5.2/', 'imports/asset-optimization/v1.3.0/'
            )))
            original = (ROOT / row['original_path']).read_bytes()
            self.assertEqual(sha256(original).hexdigest(), row['sha256'])
            self.assertEqual((ASSETS / row['file_path']).read_bytes(), original)

    def test_byte_identical_device_needs_an_explicit_alias(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'assets-module'
            shutil.copytree(ASSETS, root)
            path = root / 'assets' / 'devices_registry.csv'
            with path.open(encoding='utf-8', newline='') as file:
                reader = csv.DictReader(file)
                fields, rows = reader.fieldnames, list(reader)
            next(row for row in rows if row['device_id'] == 'mobile')['alias_of'] = ''
            with path.open('w', encoding='utf-8', newline='') as file:
                writer = csv.DictWriter(file, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, 'Undeclared duplicate asset'):
                audit(root)

    def test_quarantined_image_cannot_be_selected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'assets-module'
            shutil.copytree(ASSETS, root)
            path = root / 'assets' / 'devices_registry.csv'
            with path.open(encoding='utf-8', newline='') as f:
                reader = csv.DictReader(f)
                fields, rows = reader.fieldnames, list(reader)
            rows[0].update(availability_status='available', file_path='assets/quarantine/cloud.png')
            with path.open('w', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, 'Invalid devices asset'):
                audit(root)

class TestArchivedBundle(unittest.TestCase):
    def test_v1035_archive_checksums(self):
        script = ROOT / "imports" / "v10.3.5" / "assemble-runtime.py"
        subprocess.run([sys.executable, str(script), "--check"], check=True)
