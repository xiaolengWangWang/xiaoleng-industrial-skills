import os
import unittest
from pathlib import Path

from jsonschema import ValidationError
from PIL import Image, ImageDraw
from runtime.cli import DEFAULT_ASSETS, AssetCatalog, checked_inputs, load
from runtime.contracts import validate
from runtime.layout import Box
from runtime.poster import draw_fields
from runtime.protocol import parse_fc03_exchange

ROOT = Path(__file__).resolve().parents[1]
FONT = os.environ.get("XIAOLENG_FONT_PATH")


class TestWalkthrough(unittest.TestCase):
    def setUp(self):
        self.job = load(ROOT / "examples/modbus_fc03_walkthrough.json")
        self.shots = self.job["storyboard"]["shots"]

    def test_packets_match_fields_and_decimal_values(self):
        self.assertEqual(checked_inputs(self.job, AssetCatalog(DEFAULT_ASSETS))["shots"], 5)
        for shot in self.shots[1:3]:
            self.assertEqual(" ".join(f["value"] for f in shot["fields"]), shot["packet_label"])
        values = parse_fc03_exchange(*(s["packet_label"] for s in self.shots[1:3]))
        shown = [int(f["value"]) for f in self.shots[3]["fields"] if f.get("focus")]
        self.assertEqual(values, shown)
        self.assertEqual([f["value"] for f in self.shots[2]["fields"] if f.get("focus")], ["04"])

    def test_fields_are_bounded_and_typed(self):
        field = {"label": "站号", "value": "01"}
        for invalid in ([], [field]*7, [dict(field, label=" ")], [dict(field, focus="yes")]):
            self.shots[0]["fields"] = invalid
            with self.assertRaises(ValidationError):
                validate("storyboard", self.job["storyboard"])

    @unittest.skipUnless(FONT, "explicit font required")
    def test_focus_marks_only_the_selected_field(self):
        im = Image.new("RGB", (600, 90))
        draw_fields(ImageDraw.Draw(im), [{"label":"A","value":"01"},
                    {"label":"B","value":"02","focus":True}], Box(0,0,600,90), FONT)
        self.assertEqual(im.getpixel((450,88)), (255,187,83))
        self.assertNotEqual(im.getpixel((150,88)), (255,187,83))
