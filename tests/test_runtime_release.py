import tempfile
import unittest
from pathlib import Path
from runtime.release import evaluate_review,digest,GATES
from runtime.engine_v10_1.v10_2_release_gate import WEIGHTS
class TestRelease(unittest.TestCase):
    def test_no_manual_only_acceptance(self):
        with tempfile.TemporaryDirectory() as td:
            files={name:Path(td)/name for name in ("mp4","display_srt","tts_srt")}
            for p in files.values():p.write_bytes(p.name.encode())
            hashes={k:digest(p) for k,p in files.items()}
            gates={k:{"status":"PASS","evidence":"fixture"} for k in GATES}
            review={"hashes":hashes,"gates":gates,"criteria":{k:{"score":100,"evidence":"fixture"} for k in WEIGHTS},"reviewer":"fixture","review_date":"fixture","technical_sources":"fixture","speech_alignment_evidence":"fixture"}
            automatic={"hashes":hashes,"gates":{},"delivery_mode":"muxed_audio","voice_authorized":True}
            self.assertFalse(evaluate_review(files,review,automatic)["release_eligible"])
            automatic["gates"] = gates
            report = evaluate_review(files, review, automatic)
            self.assertEqual(report["status"], "evidence_consistent")
            self.assertFalse(report["release_eligible"])
            self.assertFalse(report["full_marks"])
            files["mp4"].write_bytes(b"changed")
            with self.assertRaises(ValueError):evaluate_review(files,review,automatic)
