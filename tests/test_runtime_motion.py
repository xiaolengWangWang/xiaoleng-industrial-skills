import os
import unittest
from pathlib import Path

from PIL import Image, ImageChops

from runtime.asset_store import DEFAULT_ASSETS
from runtime.episode import _wipe
from runtime.video import VideoRenderer, smoothstep

FONT = os.environ.get("XIAOLENG_FONT_PATH")


class TestTransition(unittest.TestCase):
    def test_wipe_is_monotone_and_has_exact_endpoints(self):
        a = Image.new("RGB", (192, 108), "black")
        b = Image.new("RGB", a.size, "white")
        for fps in (24, 30):
            n = round(.45*fps)
            frames = [_wipe(a, b, i/n) for i in range(n+1)]
            self.assertEqual(frames[0], a)
            self.assertEqual(frames[-1], b)
            for prev, cur in zip(frames, frames[1:]):
                self.assertIsNone(ImageChops.subtract(prev, cur).getbbox())
        self.assertEqual([smoothstep(t) for t in (-1, .5, 2)], [0, .5, 1])


@unittest.skipUnless(FONT and Path(FONT).is_file(), "explicit font required")
class TestDeviceMotion(unittest.TestCase):
    def prepare(self, states, resolution="1080p", fps=30):
        renderer = VideoRenderer(DEFAULT_ASSETS, font_path=FONT, resolution=resolution, fps=fps)
        nodes = [dict(device_id="plc", label="PLC", state=s) for s in states]
        scene = renderer.prepare(title="FC03", episode_tag="", nodes=nodes,
                                 mode="enterprise", subtitle="PLC", packet_label="01 03")
        return renderer, scene

    def test_entry_settles_and_keeps_text_fixed(self):
        renderer, scene = self.prepare(["running", "offline"])
        first, last = [renderer.frame(scene, t) for t in (0, 1)]
        for i, node in enumerate(scene[3]):
            box, _, _ = node["_layer"]
            area = (box.x1, box.y1, box.x2, box.y2)
            self.assertEqual(first.crop(area) == last.crop(area), i == 1)
            self.assertEqual(last.crop(area), scene[0].crop(area))
        self.assertEqual(first.crop((0,670,1920,1080)), last.crop((0,670,1920,1080)))
        self.assertEqual(renderer.frame(scene, 0), first)

    def test_link_order_and_disabled_ports(self):
        renderer, scene = self.prepare(["comm", "comm", "comm", "fault"])
        for t, expected in ((.82, 0), (1.68, 1), (2.52, None)):
            frame = renderer.frame(scene, t)
            for i, (left, right, y) in enumerate(scene[2]):
                area = (left, y-10, right, y+10)
                self.assertEqual(frame.crop(area) != scene[0].crop(area), i == expected)

    def test_dense_geometry_at_native_resolutions(self):
        for resolution, fps in (("1080p",24), ("1440p",30), ("4k",24)):
            renderer, scene = self.prepare(["comm"]*8, resolution, fps)
            for t in (0, .45, 1.24, 5.9):
                frame = renderer.frame(scene, round(t*fps)/fps)
                self.assertEqual(frame.size, (renderer.width, renderer.height))
