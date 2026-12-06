import unittest
from engine_v10_1.v10_2_srt_writer import balance_two_lines
from engine_v10_1.v10_4_pro import load_cjk_sc_bold, load_mono_bold, breathing_alpha, active_card_index

class TestEngineV104Pro(unittest.TestCase):
    def test_atomic_phrase_never_splits_mqtt_over_tls(self):
        s = "工业上云标准做法：PLC 和电表经边缘网关转 MQTT over TLS，再由 Telegraf 写入时序库。"
        lines = balance_two_lines(s, max_chars_per_line=24).splitlines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(any("MQTT over TLS" in ln for ln in lines), f"Phrase split across lines: {lines}")

    def test_fonts_and_dynamic_helpers(self):
        f_sc = load_cjk_sc_bold(32)
        fam, sty = f_sc.getname()
        self.assertIn("SC", fam)
        self.assertIn("Bold", sty)
        self.assertIsNotNone(load_mono_bold(22))
        self.assertGreaterEqual(breathing_alpha(0.25, 2.0), 100)
        self.assertEqual(active_card_index(0.5, 6.0, 3), 0)
        self.assertEqual(active_card_index(2.5, 6.0, 3), 1)
        self.assertEqual(active_card_index(5.0, 6.0, 3), 2)

if __name__ == "__main__":
    unittest.main()
