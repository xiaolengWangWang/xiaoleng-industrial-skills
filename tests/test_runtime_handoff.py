import copy
import tempfile
import unittest
from pathlib import Path
from runtime.cli import DEFAULT_ASSETS,load,checked_inputs,export_draft
from runtime.assets import AssetCatalog
ROOT=Path(__file__).resolve().parents[1]

class TestHandoff(unittest.TestCase):
    def test_example_and_draft(self):
        job=load(ROOT/"examples/modbus_fc03_draft.json")
        self.assertEqual(checked_inputs(job,AssetCatalog(DEFAULT_ASSETS))["shots"],3)
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/"draft"
            result=export_draft(job,out)
            self.assertFalse(result["release_eligible"])
            self.assertEqual(result["delivery_mode"],"silent_srt")
            self.assertTrue((out/"modbus_fc03_display.srt").is_file())
            self.assertTrue((out/"modbus_fc03_tts.srt").is_file())
            self.assertTrue((out/"manifest.json").is_file())
            with self.assertRaises(FileExistsError):export_draft(job,out)
    def test_handoff_rejects_drift(self):
        original=load(ROOT/"examples/modbus_fc03_draft.json")
        mutations=[lambda x:x["storyboard"].update(knowledge_slug="wrong"),
                   lambda x:x["storyboard"]["shots"][0].update(asset_ids=["bad"]),
                   lambda x:x["timeline"]["cues"][1].update(start_s=1),
                   lambda x:x["assets"]["resolution_audit"].update(hd_1024_count=1),
                   lambda x:x["timeline"]["cues"][0].update(display="changed")]
        for mutate in mutations:
            job=copy.deepcopy(original)
            mutate(job)
            with self.assertRaises(ValueError):checked_inputs(job,AssetCatalog(DEFAULT_ASSETS))
