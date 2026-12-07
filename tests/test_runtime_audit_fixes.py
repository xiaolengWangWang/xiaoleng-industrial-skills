import io
import json
import os
import stat
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

from runtime.asset_store import _atomic_write, _read_bounded
from runtime.inspection import _load_strict_json, inspect_episode
from scripts.test_historical_engines import _link_or_copy
from scripts.validate_skills import ROOT, _check_version_matrix_md


class TestAuditFixes(unittest.TestCase):
    def test_read_bounded_rejects_oversized_stream(self):
        data, count = _read_bounded(io.BytesIO(b"abcde"), 5)
        self.assertEqual((data, count), (b"abcde", 5))
        with self.assertRaisesRegex(ValueError, "exceeded maximum allowed size"):
            _read_bounded(io.BytesIO(b"abcdef"), 5)

    def test_atomic_write_permissions_and_idempotency(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "sub" / "asset.bin"
            payload = b"hello-asset"
            digest = sha256(payload).hexdigest()
            _atomic_write(target, payload, digest)
            self.assertEqual(target.read_bytes(), payload)
            if os.name == "posix":
                self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o644)
            # Re-writing the same verified file succeeds without clobbering
            _atomic_write(target, payload, digest)
            self.assertEqual(len(list(target.parent.iterdir())), 1)

    def test_load_strict_json_rejects_duplicates_and_symlinks(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            dup = root / "dup.json"
            dup.write_text('{"a": 1, "a": 2}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                _load_strict_json(dup)
            valid = root / "ok.json"
            valid.write_text('{"a": 1}', encoding="utf-8")
            self.assertEqual(_load_strict_json(valid), {"a": 1})
            link = root / "link.json"
            link.symlink_to(valid)
            with self.assertRaisesRegex(ValueError, "invalid or oversized JSON"):
                _load_strict_json(link)

    def test_inspect_episode_rejects_malformed_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaisesRegex(ValueError, "missing required fields"):
                inspect_episode(td, {"artifacts": {}})

    def test_version_matrix_md_matches_json_and_detects_drift(self):
        manifest = json.loads((ROOT / "docs/version-matrix.json").read_text(encoding="utf-8"))
        _check_version_matrix_md(ROOT, manifest["modules"])
        drifted = {**manifest["modules"], "xiaoleng-industrial-video": {"skill": "9.9.9", "engine": "10.0.4"}}
        with self.assertRaisesRegex(ValueError, "version mismatch"):
            _check_version_matrix_md(ROOT, drifted)

    def test_link_or_copy_creates_usable_directory(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "src"
            src.mkdir()
            (src / "sample.txt").write_text("ok", encoding="utf-8")
            dst = Path(td) / "dst"
            _link_or_copy(src, dst)
            self.assertEqual((dst / "sample.txt").read_text(encoding="utf-8"), "ok")
