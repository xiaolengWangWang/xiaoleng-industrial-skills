import os
import unittest
from engine_v10_1.v10_1_canvas import NativeCanvas, BBox
from engine_v10_1.v10_1_assets import AssetCatalogV105, STATE_SPECS
from engine_v10_1.v10_1_tts import compile_tts_text, build_synchronized_timeline
from engine_v10_1.v10_1_validator import (
    check_forbidden_glyphs,
    validate_card_count_consistency,
    validate_series_continuity,
)

class TestEngineV101Upgrade(unittest.TestCase):
    def test_native_4k_scaling_and_collision(self):
        c4k = NativeCanvas("4k")
        self.assertEqual((c4k.width, c4k.height), (3840, 2160))
        self.assertEqual(c4k.scale, 2.0)
        # Standard safe layout has zero collisions
        issues = c4k.check_collisions([c4k.safe_stage(), c4k.mascot_box(), c4k.subtitle_box()])
        self.assertEqual(issues, [])
        # Card intruding into mascot headroom triggers G09 collision
        bad_card = c4k.rect("tall_card", 1600, 700, 1850, 880)
        issues2 = c4k.check_collisions([bad_card, c4k.mascot_box()])
        self.assertIn(("tall_card", "mascot"), issues2)

    def test_tts_anti_mispronunciation_and_hex_breaks(self):
        s = "Modbus 走 RS-485，用 FC16 写 01 10 00 00 00 02，隔离 VLAN 再进 Telegraf 和 SCADA。"
        tts = compile_tts_text(s)
        self.assertIn("莫德巴斯", tts)
        self.assertIn("R S 四八五", tts)
        self.assertIn("F C 十六", tts)
        self.assertIn("零一、一零、零零、零零、零零、零二", tts)
        self.assertIn("V兰", tts)
        self.assertIn("泰勒格拉夫", tts)
        self.assertIn("斯嘎达", tts)

    def test_timeline_sync_prevents_ep12_drift(self):
        with self.assertRaises(ValueError):
            build_synchronized_timeline([["test"]], cover_s=5.0)
        shots, total = build_synchronized_timeline([["第一镜台词"], ["第二镜台词"]], cover_s=0.50)
        self.assertEqual(shots[0].start_s, 0.50)
        self.assertEqual(shots[0].cues[0][0], 0.60)
        self.assertGreater(shots[1].start_s, shots[0].end_s)
        self.assertGreater(total, shots[1].end_s)

    def test_catches_ep14_missing_card_and_ep13_ep15_series_bugs(self):
        # EP14 regression: title says 四项, only 3 cards
        ep14_err = validate_card_count_consistency("05 / 生产上线前四项必检验收卡", [{}, {}, {}])
        self.assertEqual(len(ep14_err), 1)
        self.assertEqual(validate_card_count_consistency("05 / 生产上线前四项必检验收卡", [{}, {}, {}, {}]), [])

        # EP15 regression: mentions '12 集' in 15-ep series
        ep15_err = validate_series_continuity({
            "episode_num": 15, "total_episodes": 15,
            "all_texts": ["04 / Modbus 12 集全套知识体系全景"],
            "outro_text": "Modbus 15 集全套完结",
        })
        self.assertTrue(any("12 集" in e for e in ep15_err))

        # EP13 regression: premature '全套 6 集完结' before EP15
        ep13_err = validate_series_continuity({
            "episode_num": 13, "total_episodes": 15,
            "all_texts": ["至此 Modbus 6 集全通关"],
            "outro_text": "下个系列 MQTT",
            "expected_next_keyword": "点表",
        })
        self.assertEqual(len(ep13_err), 3)

    def test_assets_v105_enterprise_guard_and_legacy_cap(self):
        assets_dir = "artifacts/file_generation/ttl=63d/intermediate/xiaoleng-industrial-assets-updated/assets"
        cat = AssetCatalogV105(assets_dir)
        self.assertEqual(len(cat.devices), 47)
        self.assertEqual(len(STATE_SPECS), 6)
        # Enterprise mode must reject mascot
        with self.assertRaises(ValueError):
            cat.resolve_mascot("enterprise", "mascot_09")
        self.assertIsNone(cat.resolve_mascot("enterprise", None))
        # HD device allows full 600px render without caution
        hd = cat.resolve_device("kafka", target_px=600)
        self.assertFalse(hd["needs_upscale_caution"])
        self.assertEqual(hd["render_px"], 600)
        # Legacy device capped at 1.5x
        leg = cat.resolve_device("ball_valve", target_px=600, orig_short_side=340)
        self.assertTrue(leg["needs_upscale_caution"])
        self.assertEqual(leg["render_px"], 510)

    def test_forbidden_glyphs(self):
        self.assertEqual(len(check_forbidden_glyphs(["错误 ✗ 2⁵"])), 1)
        self.assertEqual(check_forbidden_glyphs(["错误 × 2^5"]), [])

if __name__ == "__main__":
    unittest.main()
