import os
import tempfile
import unittest
from engine_v10_1.v10_1_tts import build_synchronized_timeline
from engine_v10_1.v10_2_srt_writer import balance_two_lines, export_dual_srt
from engine_v10_1.v10_2_renderer import NativeFrameRenderer
from engine_v10_1.v10_2_release_gate import compute_weighted_score

class TestEngineV102EndToEnd(unittest.TestCase):
    def test_balanced_two_lines_no_orphan_punct(self):
        wrapped = balance_two_lines("Modbus TCP 严禁暴露公网，必须留在内网 VLAN 并经边缘网关加密上云。", max_chars_per_line=22)
        lines = wrapped.splitlines()
        self.assertLessEqual(len(lines), 2)
        for ln in lines:
            self.assertNotIn(ln[0], "，。！？、：；")

    def test_dual_srt_export(self):
        shots, _ = build_synchronized_timeline([
            ["Modbus 走 RS-485 采集三相智能电表，FC16 写入 01 10 00 00 00 02。"]
        ])
        with tempfile.TemporaryDirectory() as td:
            d_p, t_p = export_dual_srt(shots, td, "ep_demo")
            d_txt = open(d_p, encoding="utf-8").read()
            t_txt = open(t_p, encoding="utf-8").read()
            self.assertIn("Modbus", d_txt)
            self.assertIn("莫德巴斯", t_txt)
            self.assertIn("零一、一零、零零、零零、零零、零二", t_txt)

    def test_live_1080p_render_with_v1052_assets(self):
        assets_dir = "artifacts/file_generation/ttl=63d/intermediate/xiaoleng-industrial-assets-updated/assets"
        out_png = "artifacts/file_generation/ttl=63d/output/engine_v10_2_live_demo.png"
        renderer = NativeFrameRenderer(assets_dir, resolution="1080p")
        res = renderer.render_topology_frame(
            out_path=out_png,
            header_title="Engine V10.2.0 原生渲染验证：Modbus → MQTT 全链路",
            episode_tag="V10.2.0 · 实帧验证",
            nodes=[
                {"device_id": "energy_meter", "label": "三相智能电表", "state": "comm"},
                {"device_id": "gateway", "label": "边缘安全网关", "state": "running"},
                {"device_id": "mqtt_broker", "label": "EMQX 消息代理", "state": "running"},
                {"device_id": "kafka", "label": "Kafka 集群", "state": "idle"},
            ],
            packet_bytes=[("01", "#06B6D4"), ("03", "#F59E0B"), ("00 00", "#38BDF8"), ("00 02", "#10B981"), ("C4 0B", "#10B981")],
            subtitle="V10.5.2 高清 2.5D 设备 + 12 款统一透明立绘 + G09 碰撞门禁零冲突",
            mode="channel",
            mascot_id="mascot_09",
        )
        self.assertEqual(res["size"], (1920, 1080))
        self.assertEqual(res["collisions"], [])
        self.assertTrue(os.path.exists(out_png))

    def test_weighted_score(self):
        s = compute_weighted_score({
            "technical_accuracy": 100, "cover_brand": 95, "body_visual": 95,
            "animation": 90, "subtitle": 100, "video_encoding": 100, "audio": 0,
        })
        self.assertEqual(s, 87.0)

if __name__ == "__main__":
    unittest.main()
