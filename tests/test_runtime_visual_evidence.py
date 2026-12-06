import tempfile
import unittest
from pathlib import Path
from PIL import Image
from runtime.visual_verify import frame_reference,compare_frame,FRAME_BYTES

class TestVisualEvidence(unittest.TestCase):
    def test_frame_reference_and_difference(self):
        original=frame_reference(Image.new("RGB",(1920,1080),"black"))
        self.assertEqual(len(original),FRAME_BYTES)
        self.assertEqual(compare_frame(original,original),(0,0,0))
        wrong=frame_reference(Image.new("RGB",(1920,1080),"white"))
        self.assertEqual(compare_frame(original,wrong),(255,255,1))
        with self.assertRaises(ValueError):compare_frame(original,wrong[:-1])
    def test_subtitle_region(self):
        original=bytes(FRAME_BYTES)
        changed=bytearray(original)
        changed[43*96*3:]=bytes([50])*(11*96*3)
        mean,subtitle,ratio=compare_frame(original,changed)
        self.assertEqual(subtitle,50)
        self.assertGreater(ratio,.05)

    def test_equal_luminance_color_corruption(self):
        red=Image.new("RGB",(96,54),(255,0,0))
        green=Image.new("RGB",(96,54),(0,130,0))
        self.assertEqual(red.convert("L").tobytes(),green.convert("L").tobytes())
        self.assertEqual(compare_frame(frame_reference(red),frame_reference(green)),(255,255,1))
