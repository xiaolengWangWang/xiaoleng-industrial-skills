"""Regression tests for backward-compatible multi-background, parity, alias and font updates."""
import copy
import csv
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from PIL import Image, ImageDraw

from runtime.assets import AssetCatalog, DEFAULT_BACKGROUND, PORTRAIT_BACKGROUND, REGISTERED_BACKGROUNDS
from runtime.branding import background
from runtime.cli import DEFAULT_ASSETS, load
from runtime.contracts import validate, validate_handoff
from runtime.fonts import check_glyphs, fit_text
from runtime.layout import Box
from runtime.poster import prepare_device_image
from runtime.video import _HIGHLIGHT_RE, _HIGHLIGHT_SET

ROOT = Path(__file__).resolve().parents[1]
FONT = os.environ.get("XIAOLENG_FONT_PATH", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")


def _make_temp_catalog(td, *, include_portrait=False, corrupt_bg=False, cyclic_alias=False):
    root = Path(td) / "assets"
    (root / "devices").mkdir(parents=True)
    (root / "characters").mkdir(parents=True)
    (root / "backgrounds").mkdir(parents=True)

    # Wide 1U-like transparent RGBA device on 1024x1024 canvas
    hd = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    ImageDraw.Draw(hd).rectangle((80, 300, 940, 720), fill=(220, 60, 40, 255))
    hd.save(root / "devices" / "rack.png", "PNG")
    hd.save(root / "devices" / "rack_alias.png", "PNG")

    empty = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    empty.save(root / "devices" / "empty.png", "PNG")

    legacy = Image.new("RGBA", (100, 100), (20, 180, 120, 255))
    legacy.save(root / "devices" / "legacy_dev.png", "PNG")

    # 16:9 background with distinct red left/right bars and blue center square
    land = Image.new("RGB", (1600, 900), (200, 30, 30))
    ImageDraw.Draw(land).rectangle((550, 0, 1050, 900), fill=(20, 90, 200))
    bg_file = root / "backgrounds" / "cover_bg_industrial_16x9.jpg"
    if corrupt_bg:
        bg_file.write_bytes(b"not-an-image")
    else:
        land.save(bg_file, "JPEG", quality=95)

    stage = Image.new("RGB", (1600, 900), (15, 25, 45))
    stage.save(root / "backgrounds" / "stage_bg_dark_grid_16x9.jpg", "JPEG", quality=95)

    if include_portrait:
        port = Image.new("RGB", (900, 1600), (20, 170, 90))
        port.save(root / "backgrounds" / "poster_bg_vertical_9x16.jpg", "JPEG", quality=95)

    rows = [
        {"device_id": "rack", "display_name": "Rack", "category": "自动化", "file_path": "assets/devices/rack.png", "notes": "", "availability_status": "available", "resolution_tier": "hd_1024", "alias_of": "rack_alias" if cyclic_alias else ""},
        {"device_id": "rack_alias", "display_name": "Rack Alias", "category": "自动化", "file_path": "assets/devices/rack_alias.png", "notes": "", "availability_status": "available", "resolution_tier": "hd_1024", "alias_of": "rack"},
        {"device_id": "empty", "display_name": "Empty", "category": "自动化", "file_path": "assets/devices/empty.png", "notes": "", "availability_status": "available", "resolution_tier": "hd_1024", "alias_of": ""},
        {"device_id": "legacy_dev", "display_name": "Legacy", "category": "仪表", "file_path": "assets/devices/legacy_dev.png", "notes": "", "availability_status": "available", "resolution_tier": "legacy", "alias_of": ""},
    ]
    with (root / "devices_registry.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    with (root / "characters_registry.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["character_id", "file_path", "status"])
        w.writeheader()
    return root


class TestRuntimeOptimizations(unittest.TestCase):
    def test_schema_accepts_all_four_registered_backgrounds(self):
        job = load(ROOT / "examples/modbus_fc03_channel.json")
        for rel in REGISTERED_BACKGROUNDS:
            candidate = copy.deepcopy(job["assets"])
            candidate["background"]["local_path"] = rel
            self.assertEqual(validate("assets", candidate), candidate)

    def test_background_cover_fit_and_portrait_auto_selection(self):
        with tempfile.TemporaryDirectory() as td:
            cat_land = AssetCatalog(_make_temp_catalog(td, include_portrait=False))
            self.assertEqual(cat_land.resolve_background().name, "cover_bg_industrial_16x9.jpg")
            self.assertEqual(cat_land.resolve_background("assets/backgrounds/stage_bg_dark_grid_16x9.jpg").name, "stage_bg_dark_grid_16x9.jpg")
            with self.assertRaises(ValueError):
                cat_land.resolve_background("assets/backgrounds/unknown_bg.jpg")
            # Center-crop of 16:9 image into 9:16 portrait retains the center blue band, avoiding full-width stretch
            fitted = background(cat_land, (450, 800), "channel")
            self.assertEqual(fitted.size, (450, 800))
            r, g, b = fitted.getpixel((10, 400))
            self.assertGreater(b, r + 80)

        with tempfile.TemporaryDirectory() as td:
            cat_port = AssetCatalog(_make_temp_catalog(td, include_portrait=True))
            auto_port = background(cat_port, (450, 800), "channel")
            r, g, b = auto_port.getpixel((225, 400))
            self.assertGreater(g, b + 40)
            explicit = background(cat_port, (450, 800), "channel", background_path=DEFAULT_BACKGROUND)
            r2, g2, b2 = explicit.getpixel((225, 400))
            self.assertGreater(b2, g2 + 40)

        with tempfile.TemporaryDirectory() as td:
            cat_bad = AssetCatalog(_make_temp_catalog(td, corrupt_bg=True))
            with self.assertRaises(Exception):
                cat_bad.resolve_background()

    def test_enterprise_background_remains_neutral(self):
        im = background(None, (640, 360), "enterprise", background_path=DEFAULT_BACKGROUND)
        self.assertEqual(im.size, (640, 360))
        self.assertEqual(im.getpixel((1, 1)), (10, 18, 34))

    def test_prepare_device_image_crop_wide_box_offline_and_legacy_guard(self):
        with tempfile.TemporaryDirectory() as td:
            cat = AssetCatalog(_make_temp_catalog(td))
            info = cat.resolve_device("rack", 380)
            with Image.open(info["path"]) as src:
                normal = prepare_device_image(src, info, "running", (380, 300))
                offline = prepare_device_image(src, info, "offline", (380, 300))
            # Tight bbox cropped (861x421) fits wide 380px instead of being squeezed to 300px
            self.assertEqual(normal.width, 380)
            self.assertLess(normal.height, 200)
            nr, ng, nb, na = normal.getpixel((normal.width // 2, normal.height // 2))
            or_, og, ob, oa = offline.getpixel((offline.width // 2, offline.height // 2))
            self.assertGreater(nr - nb, 100)
            self.assertLess(abs(or_ - ob), 40)
            self.assertEqual(oa, round(na * 0.65))

            empty_info = cat.resolve_device("empty", 300)
            with Image.open(empty_info["path"]) as src:
                with self.assertRaisesRegex(ValueError, "empty device alpha"):
                    prepare_device_image(src, empty_info, "idle", (300, 300))

            leg_info = cat.resolve_device("legacy_dev", 380)
            self.assertEqual(leg_info["render_px"], 150)
            with Image.open(leg_info["path"]) as src:
                leg = prepare_device_image(src, leg_info, "running", (380, 300))
            self.assertEqual(leg.size, (100, 100))

    def test_canonical_device_alias_collision_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            cat = AssetCatalog(_make_temp_catalog(td))
            self.assertEqual(cat.canonical_device_id("rack_alias"), "rack")
        with tempfile.TemporaryDirectory() as td:
            cat_cyc = AssetCatalog(_make_temp_catalog(td, cyclic_alias=True))
            with self.assertRaisesRegex(ValueError, "cyclic device alias"):
                cat_cyc.canonical_device_id("rack")

        catalog = AssetCatalog(DEFAULT_ASSETS)
        self.assertEqual(catalog.canonical_device_id("mobile"), "mobile_app")
        self.assertEqual(catalog.canonical_device_id("pc"), "monitor")
        self.assertEqual(catalog.canonical_device_id("sensor"), "temp_sensor")

        job = load(ROOT / "examples/modbus_fc03_draft.json")
        sample = copy.deepcopy(job["assets"]["nodes"][0])
        m_tier = catalog.devices["mobile_app"]["resolution_tier"]
        node_a = {**sample, "asset_id": "mobile_app", "display_name": "App", "resolution_tier": m_tier, "local_path": "assets/devices/mobile_app.png"}
        node_b = {**sample, "asset_id": "mobile", "display_name": "Mobile", "resolution_tier": m_tier, "local_path": "assets/devices/mobile.png"}
        job["assets"]["nodes"].extend([node_a, node_b])
        hd = sum(1 for n in job["assets"]["nodes"] if n["resolution_tier"] == "hd_1024")
        leg = len(job["assets"]["nodes"]) - hd
        job["assets"]["resolution_audit"] = {"hd_1024_count": hd, "legacy_count": leg, "needs_upscale_caution": bool(leg)}
        with self.assertRaisesRegex(ValueError, "duplicate canonical device"):
            validate_handoff(job["knowledge"], job["assets"], job["storyboard"], job["timeline"], catalog)

    def test_handoff_rejects_missing_registered_background(self):
        catalog = AssetCatalog(DEFAULT_ASSETS)
        job = load(ROOT / "examples/modbus_fc03_channel.json")
        if not catalog.has_background(PORTRAIT_BACKGROUND):
            job["assets"]["background"]["local_path"] = PORTRAIT_BACKGROUND
            with self.assertRaises(ValueError):
                validate_handoff(job["knowledge"], job["assets"], job["storyboard"], job["timeline"], catalog)

    def test_highlight_regex_matches_new_protocols_without_partial_digits(self):
        tokens = [p for p in _HIGHLIGHT_RE.split("西门子S7端口102读取DB块，分辨率1024") if p in _HIGHLIGHT_SET]
        self.assertEqual(tokens, ["S7", "102", "DB块"])
        tokens2 = [p for p in _HIGHLIGHT_RE.split("OPC UA 4840 与 MQTT over TLS 8883 经 RS-485 接入") if p in _HIGHLIGHT_SET]
        self.assertEqual(tokens2, ["OPC UA", "4840", "MQTT over TLS", "8883", "RS-485"])

    @unittest.skipUnless(Path(FONT).is_file(), "font unavailable")
    def test_fit_text_checks_glyphs_once_per_call(self):
        canvas = Image.new("RGB", (200, 100))
        draw = ImageDraw.Draw(canvas)
        with mock.patch("runtime.fonts.check_glyphs", wraps=check_glyphs) as spy:
            fit_text(draw, "西门子S7协议读写测试长文本", Box(0, 0, 200, 100), FONT, preferred=60, minimum=12)
            self.assertEqual(spy.call_count, 1)


@unittest.skipUnless(Path(FONT).is_file(), "font unavailable")
class TestPresentation(unittest.TestCase):
    def test_dense_points_keep_all_text(self):
        from runtime.poster import _draw_points
        draw = ImageDraw.Draw(Image.new("RGB", (600, 380)))
        points = ["PLC", "网关", "RS-485", "Modbus", "CRC"]
        with mock.patch.object(draw, "text", wraps=draw.text) as paint:
            _draw_points(draw, points, Box(0, 0, 600, 380), FONT)
        self.assertEqual([call.args[1] for call in paint.call_args_list],
                         [f"{i}. {value}" for i, value in enumerate(points, 1)])

    def test_mixed_script_runs_share_baseline(self):
        from runtime.video import VideoRenderer
        renderer = VideoRenderer(DEFAULT_ASSETS, font_path=FONT)
        original = ImageDraw.ImageDraw.text
        runs = {}
        def record(draw, xy, text, *args, **kwargs):
            if text in ("读取", "PLC", "数据"):
                runs[text] = (xy[1], kwargs.get("anchor"))
            return original(draw, xy, text, *args, **kwargs)
        with mock.patch.object(ImageDraw.ImageDraw, "text", record):
            renderer.prepare(title="FC03", episode_tag="", mode="enterprise",
                             nodes=[dict(device_id="gateway", label="网关")],
                             subtitle="读取PLC数据", packet_label="")
        self.assertEqual(set(runs), {"读取", "PLC", "数据"})
        self.assertEqual(len(set(runs.values())), 1)
        self.assertEqual(runs["PLC"][1], "ls")

    def test_animation_leaves_offline_links_and_base_unchanged(self):
        from runtime.video import VideoRenderer
        renderer = VideoRenderer(DEFAULT_ASSETS, font_path=FONT)
        nodes = [dict(device_id="plc", label="PLC", state="comm"),
                 dict(device_id="gateway", label="网关", state="offline")]
        scene = renderer.prepare(title="FC03", episode_tag="", nodes=nodes,
                                 mode="enterprise", subtitle="", packet_label="")
        base, cards, links, _ = scene
        original = base.tobytes()
        frame = renderer.frame(scene, 2/3)
        self.assertEqual(frame.mode, "RGB")
        self.assertEqual(base.tobytes(), original)
        x1, x2, y = links[0]
        region = (x1, y-10, x2, y+10)
        self.assertEqual(frame.crop(region).tobytes(), base.crop(region).tobytes())
        self.assertNotEqual(frame.getpixel((cards[0].x1+20, cards[0].y1+31)),
                            base.getpixel((cards[0].x1+20, cards[0].y1+31)))


if __name__ == "__main__":
    unittest.main()
