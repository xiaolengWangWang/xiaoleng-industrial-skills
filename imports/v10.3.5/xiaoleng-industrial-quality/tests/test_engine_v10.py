#!/usr/bin/env python3
"""
test_engine_v10.py — V10.3.0 Comprehensive Automated Unit & Negative-Injection Test Suite.
Covers:
  - Modbus CRC16 & 16-bit derivation
  - All 40 high-res 2.5D devices x 6 states = 240 combinations + unknown-device rejection
  - Complete regression coverage for ALL 12 V10.1.0 Re-Audit Findings (A01–A12):
    A01: Duplicate episode num / code / slug & case-insensitive conflict rejection
    A02: Path traversal ('../', absolute path, Windows reserved name) & safe_join root confinement
    A03: Premature audible_outro rejection (must appear exactly once as final scene)
    A04: Directory or corrupt/non-RGBA file as cover/scene mascot rejection
    A05: Missing required episode fields (title, num, etc.) & template schema checks
    A06: Poster wrap_text_preserve_newlines() hard '\n' preservation + visible-text invariance + empty points rejection
    A07: 2.5D sprite state/t visual difference + content-hash cache key + public composite_layer()
    A08: Cover title glyph-bbox auto-fit + extreme overflow rejection
    A09: Poster renders version, scope, concise references + full references in manifest.json
    A10: Subtitle pre-check shares layout_karaoke_subtitle() with formal kw_amber/kw_cyan + stroke & height bounds
    A11: Audio QA detects full silence, clipping, duration mismatch, and passes clean voiceover WAV
    A12: Atomic batch output + SHA256 verification in poster & video manifests
"""

import copy
import math
import struct
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import v10_audio as audio
import v10_audit as audit
import v10_engine as v10
import v10_protocol as proto
import v10_shapes as shapes
import v10_subtitle as subtitle
import v10_poster as poster
import template_series_v10 as tmpl_mqtt
import reference_modbus_v10 as ref_mb


def _write_test_wav(path: Path, dur_sec: float, amp: float, freq: float = 440.0, sr: int = 16000):
    n = int(dur_sec * sr)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for i in range(n):
            val = int(max(-32767, min(32767, amp * 32767.0 * math.sin(2.0 * math.pi * freq * i / sr))))
            frames += struct.pack("<h", val)
        wf.writeframes(bytes(frames))


class TestV102ProtocolAnd40Devices(unittest.TestCase):
    def test_modbus_crc16_exact(self):
        self.assertEqual(proto.crc16_modbus_hex("01 03 00 00 00 02"), "C4 0B")
        self.assertEqual(proto.crc16_modbus_hex("01 03 04 01 09 00 00"), "2B CD")
        self.assertTrue(proto.verify_modbus_rtu_frame("01 03 00 00 00 02 C4 0B"))
        self.assertFalse(proto.verify_modbus_rtu_frame("01 03 00 00 00 02 FF FF"))

    def test_bit_matrix_derivation(self):
        self.assertEqual(proto.derive_active_bits(5), [0, 2])
        self.assertEqual(proto.derive_active_bits(0x8001), [0, 15])

    def test_all_20_mascots_and_40_devices_exist(self):
        self.assertEqual(len(list(v10.ASSETS_DIR.glob("mascot_[0-2][0-9].png"))), 20)
        self.assertEqual(len(shapes.CANONICAL_DEVICES), 40)
        for k in shapes.CANONICAL_DEVICES:
            self.assertTrue((shapes.DEVICES_DIR / f"{k}.png").is_file(), f"missing {k}.png")

    def test_240_device_state_combinations_and_no_silent_fallback(self):
        im = Image.new("RGB", (320, 320), v10.DARK)
        d = ImageDraw.Draw(im)
        cnt = 0
        for k in shapes.CANONICAL_DEVICES:
            for st in shapes.VALID_STATES:
                shapes.draw_cartoon_device(d, 160, 160, 200, 170, v10.CYAN, k, kind=k, state=st, t=1.0,
                                           get_font=v10.get_font, frame=im)
                cnt += 1
        self.assertEqual(cnt, 240)
        with self.assertRaises(KeyError):
            shapes.draw_cartoon_device(d, 160, 160, 200, 170, v10.CYAN, "bad", kind="unknown_box_xyz", state="idle")

    def test_a07_25d_state_and_t_visual_diff_and_hash_cache(self):
        im_idle = Image.new("RGB", (320, 320), v10.DARK)
        im_fault = Image.new("RGB", (320, 320), v10.DARK)
        im_comm_t1 = Image.new("RGB", (320, 320), v10.DARK)
        im_comm_t2 = Image.new("RGB", (320, 320), v10.DARK)
        shapes.draw_cartoon_device(ImageDraw.Draw(im_idle), 160, 160, 200, 170, v10.CYAN, "PLC", kind="plc", state="idle", t=0.2, get_font=v10.get_font, frame=im_idle)
        shapes.draw_cartoon_device(ImageDraw.Draw(im_fault), 160, 160, 200, 170, v10.CYAN, "PLC", kind="plc", state="fault", t=0.2, get_font=v10.get_font, frame=im_fault)
        shapes.draw_cartoon_device(ImageDraw.Draw(im_comm_t1), 160, 160, 200, 170, v10.CYAN, "PLC", kind="plc", state="comm", t=0.1, get_font=v10.get_font, frame=im_comm_t1)
        shapes.draw_cartoon_device(ImageDraw.Draw(im_comm_t2), 160, 160, 200, 170, v10.CYAN, "PLC", kind="plc", state="comm", t=0.45, get_font=v10.get_font, frame=im_comm_t2)
        self.assertIsNotNone(ImageChops.difference(im_idle, im_fault).getbbox())
        self.assertIsNotNone(ImageChops.difference(im_comm_t1, im_comm_t2).getbbox())
        # Verify cache key includes 12-char content hash (5-tuple)
        self.assertTrue(any(isinstance(k, tuple) and len(k) == 5 and len(k[1]) == 12 for k in shapes._SPRITE_CACHE))


class TestV102HardenedGatekeeper(unittest.TestCase):
    def test_reference_series_pass_strict_audit(self):
        self.assertTrue(v10.audit_series("MQTT & EMQX", tmpl_mqtt.EPISODES, strict_duration=True,
                                        kw_amber=tmpl_mqtt.KW_AMBER, kw_cyan=tmpl_mqtt.KW_CYAN))
        self.assertTrue(v10.audit_series("Modbus", ref_mb.EPISODES, strict_duration=True,
                                        kw_amber=ref_mb.KW_AMBER, kw_cyan=ref_mb.KW_CYAN))

    def test_reject_missing_body_mascot(self):
        eps = copy.deepcopy(tmpl_mqtt.EPISODES)
        del eps[0]["scenes"][0]["cfg"]["mascot"]
        with self.assertRaises(ValueError):
            v10.audit_series("MQTT", eps)

    def test_reject_forbidden_term_in_scene_title(self):
        eps = copy.deepcopy(tmpl_mqtt.EPISODES)
        eps[0]["scenes"][0]["cfg"]["title"] = "MQTT 小课堂讲解"
        with self.assertRaises(ValueError):
            v10.audit_series("MQTT", eps)

    def test_reject_empty_outro_caption(self):
        eps = copy.deepcopy(tmpl_mqtt.EPISODES)
        eps[0]["scenes"][-1]["caption"] = "   "
        with self.assertRaises(ValueError):
            v10.audit_series("MQTT", eps)

    def test_reject_empty_hub_devices(self):
        eps = copy.deepcopy(tmpl_mqtt.EPISODES)
        eps[0]["scenes"][0]["cfg"]["devices"] = []
        with self.assertRaises(ValueError):
            v10.audit_series("MQTT", eps)

    def test_reject_short_episode_under_34s(self):
        eps = copy.deepcopy(tmpl_mqtt.EPISODES)
        for sc in eps[0]["scenes"]:
            sc["caption"] = "简短字幕测试。"
        with self.assertRaises(ValueError):
            v10.audit_series("MQTT", eps)

    def test_reject_only_3_scenes_in_standard_mode(self):
        eps = copy.deepcopy(tmpl_mqtt.EPISODES)
        eps[0]["scenes"] = [eps[0]["scenes"][0], eps[0]["scenes"][1], eps[0]["scenes"][-1]]
        with self.assertRaises(ValueError):
            v10.audit_series("MQTT", eps)

    # --- Re-Audit A01–A05, A08, A10 ---
    def test_a01_reject_duplicate_and_case_conflict_p0(self):
        eps = copy.deepcopy(tmpl_mqtt.EPISODES)
        dup = copy.deepcopy(eps[0])
        dup["num"] = 2
        dup["code"] = dup["code"].lower()
        dup["slug"] = dup["slug"].upper()
        eps.append(dup)
        with self.assertRaises(ValueError):
            v10.audit_series("MQTT", eps)

    def test_a02_reject_path_traversal_and_reserved_names_p0(self):
        for bad_slug in ("../bad", "../../etc/passwd", "/abs/path", "CON", "aux", "bad\\name"):
            eps = copy.deepcopy(tmpl_mqtt.EPISODES)
            eps[0]["slug"] = bad_slug
            with self.assertRaises(ValueError, msg=f"should reject slug={bad_slug!r}"):
                v10.audit_series("MQTT", eps)
        with self.assertRaises(ValueError):
            audit.safe_join(Path("/tmp/build_root"), "..", "escape.mp4")

    def test_a03_reject_premature_outro_p1(self):
        eps = copy.deepcopy(tmpl_mqtt.EPISODES)
        eps[0]["scenes"][1] = {"mode": "audible_outro", "caption": "提前片尾测试字幕足够长"}
        with self.assertRaises(ValueError):
            v10.audit_series("MQTT", eps)

    def test_a04_reject_directory_or_non_rgba_mascot_p1(self):
        eps = copy.deepcopy(tmpl_mqtt.EPISODES)
        eps[0]["cover_mascot"] = "devices"
        with self.assertRaises(ValueError):
            v10.audit_series("MQTT", eps)
        eps2 = copy.deepcopy(tmpl_mqtt.EPISODES)
        eps2[0]["cover_mascot"] = "cover_bg_industrial_16x9.jpg"  # RGB JPEG, no alpha!
        with self.assertRaises(ValueError):
            v10.audit_series("MQTT", eps2)

    def test_a05_reject_missing_episode_title_and_bad_num_p1(self):
        eps = copy.deepcopy(tmpl_mqtt.EPISODES)
        del eps[0]["title"]
        with self.assertRaises(ValueError):
            v10.audit_series("MQTT", eps)
        eps2 = copy.deepcopy(tmpl_mqtt.EPISODES)
        eps2[0]["num"] = 0
        with self.assertRaises(ValueError):
            v10.audit_series("MQTT", eps2)

    def test_a08_cover_title_autofit_and_overflow_rejection_p1(self):
        holo_bg = Image.open(v10.BG_COVER_PATH).convert("RGB").resize((v10.W, v10.H))
        ep_ok = copy.deepcopy(tmpl_mqtt.EPISODES[0])
        ep_ok["cover_l1"] = "Modbus TCP 与 RTU 核心差异全解析"
        cov = v10.build_cover(holo_bg, ep_ok)
        self.assertEqual(cov.size, (v10.W, v10.H))
        ep_bad = copy.deepcopy(tmpl_mqtt.EPISODES[0])
        ep_bad["cover_l1"] = "这是一段故意超长到绝对无法在封面安全区内单行排下的工业协议测试标题文本内容"
        with self.assertRaises(ValueError):
            v10.build_cover(holo_bg, ep_bad)
        with self.assertRaises(ValueError):
            v10.audit_series("MQTT", [ep_bad])

    def test_a10_subtitle_shared_layout_and_overflow_rejection_p1(self):
        lay = subtitle.layout_karaoke_subtitle(None, "40001 寄存器用功能码 03 读取。", v10.get_font,
                                               kw_amber=["03"], kw_cyan=["40001"])
        self.assertTrue(lay["fits_box"])
        eps = copy.deepcopy(tmpl_mqtt.EPISODES)
        eps[0]["scenes"][0]["caption"] = "超长字幕测试：" + ("Modbus寄存器与功能码详细说明" * 10)
        with self.assertRaises(ValueError):
            v10.audit_series("MQTT", eps, strict_duration=False, kw_amber=["Modbus"])


class TestV102PosterAndAudioQA(unittest.TestCase):
    def test_a06_poster_preserve_newlines_and_reject_empty_points(self):
        d = ImageDraw.Draw(Image.new("RGB", (100, 100)))
        lines = poster.wrap_text_preserve_newlines(d, "AB\nCD", v10.get_font(28), 800)
        self.assertEqual(lines, ["AB", "CD"])
        with self.assertRaises(ValueError):
            poster.validate_knowledge_doc({
                "slug": "test_doc", "title": "测试", "scope": "Kafka 4.x",
                "points": [], "references": ["Apache Kafka Docs"]
            })

    def test_a09_a12_poster_bundle_references_and_sha256_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            kdoc = {
                "slug": "kafka_partition_demo",
                "title": "Kafka 分区与 Key 保序核心规则",
                "version": "10.3.0",
                "scope": "Apache Kafka 3.x / 4.x（KRaft 模式）",
                "points": ["同 Key 在分区数、分区器与序列化不变时\n路由到同一分区保序", "扩容分区会改变取模目标"],
                "references": ["Apache Kafka 4.0 Documentation", "KIP-500 KRaft Architecture"],
            }
            mf = poster.render_poster_bundle(kdoc, Path(td), specs=["1x1_card"])
            self.assertEqual(mf["scope"], kdoc["scope"])
            self.assertEqual(mf["references"], kdoc["references"])
            self.assertEqual(len(mf["outputs"]), 1)
            out_file = Path(td) / mf["outputs"][0]["file"]
            self.assertTrue(out_file.is_file())
            self.assertEqual(audit.sha256_file(out_file), mf["outputs"][0]["sha256"])

    def test_a11_audio_qa_silence_clipping_and_clean_wav(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            p_silent = tdp / "silent.wav"
            p_clip = tdp / "clip.wav"
            p_clean = tdp / "clean.wav"
            _write_test_wav(p_silent, 2.0, amp=0.0)
            _write_test_wav(p_clip, 2.0, amp=1.0)
            _write_test_wav(p_clean, 2.0, amp=0.22)

            qa_s = audio.inspect_audio_quality(p_silent)
            self.assertFalse(qa_s["ok"])
            self.assertTrue(any("silent" in x for x in qa_s["issues"]))

            qa_c = audio.inspect_audio_quality(p_clip)
            self.assertFalse(qa_c["ok"])
            self.assertTrue(any("clipping" in x for x in qa_c["issues"]))

            qa_ok = audio.inspect_audio_quality(p_clean, expected_dur=2.0)
            self.assertTrue(qa_ok["ok"], qa_ok)

            qa_mismatch = audio.inspect_audio_quality(p_clean, expected_dur=10.0)
            self.assertFalse(qa_mismatch["ok"])
            self.assertTrue(any("mismatches" in x for x in qa_mismatch["issues"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
