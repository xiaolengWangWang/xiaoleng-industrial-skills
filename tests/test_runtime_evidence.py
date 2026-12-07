import tempfile
import unittest
from pathlib import Path
from runtime.layout import Box,assert_regions,assert_inside
from runtime.alignment import validate_word_alignment
from runtime.release import digest

class TestEvidence(unittest.TestCase):
    def test_geometry(self):
        assert_regions(100,100,{"a":Box(0,0,20,20),"b":Box(32,0,50,20)},gap=12)
        with self.assertRaises(ValueError):assert_regions(100,100,{"a":Box(0,0,20,20),"b":Box(19,0,50,20)})
        with self.assertRaises(ValueError):assert_regions(100,100,{"a":Box(0,0,101,20)})
        with self.assertRaises(ValueError):assert_inside(Box(0,0,11,10),Box(0,0,10,10),"glyph")
    def test_alignment_binding(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"voice.wav";path.write_bytes(b"fixture")
            record={"sha256":digest(path),"method":"test fixture","words":[{"text":"读取","start_s":0,"end_s":.3},{"text":"值","start_s":.4,"end_s":.6}]}
            result=validate_word_alignment(path,"读取值",record,cue_seconds=1)
            self.assertEqual(result["status"],"STRUCTURE_VALID")
            self.assertEqual(result["speech_correctness"],"NOT_RUN")
            with self.assertRaises(ValueError):validate_word_alignment(path,"写入值",record,cue_seconds=1)
            record["words"][1]["start_s"]=.2
            with self.assertRaises(ValueError):validate_word_alignment(path,"读取值",record,cue_seconds=1)
