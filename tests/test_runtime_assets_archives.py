import csv
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from runtime.assets import AssetCatalog
from scripts.audit_archives import audit

ROOT = Path(__file__).resolve().parents[1]

class TestArchiveChecks(unittest.TestCase):
    def test_archived_checksums(self):
        result = audit()
        self.assertEqual(len(result["known_missing"]), 6)

class TestAssetPaths(unittest.TestCase):
    def test_current_catalog(self):
        catalog = AssetCatalog(ROOT / "xiaoleng-industrial-assets" / "assets")
        self.assertTrue(catalog.resolve_background().is_file())
        self.assertEqual(catalog.resolve_device("plc", 512)["size"], (1024,1024))
        self.assertTrue(catalog.resolve_mascot("channel","mascot_09").is_file())
        self.assertIsNone(catalog.resolve_mascot("enterprise",None))
        for mode, ident in [("unknown","mascot_09"), ("enterprise","mascot_09"), ("channel","../outside"), ("channel","not_registered")]:
            with self.assertRaises(ValueError):
                catalog.resolve_mascot(mode,ident)

    def test_actual_legacy_dimensions_and_bad_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "devices").mkdir()
            Image.new("RGBA",(100,150)).save(root/"devices"/"demo.png")
            fields = ["device_id","file_path","availability_status","resolution_tier"]
            rows = [{"device_id":"demo","file_path":"assets/devices/demo.png","availability_status":"available","resolution_tier":"legacy"},
                    {"device_id":"bad","file_path":"assets/devices/../outside.png","availability_status":"available","resolution_tier":"legacy"}]
            with (root/"devices_registry.csv").open("w",newline="") as f:
                writer = csv.DictWriter(f,fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
            (root/"characters_registry.csv").write_text("character_id,file_path,status\n")
            catalog = AssetCatalog(root)
            self.assertEqual(catalog.resolve_device("demo",1000)["render_px"],150)
            with self.assertRaises(ValueError):
                catalog.resolve_device("bad",100)
