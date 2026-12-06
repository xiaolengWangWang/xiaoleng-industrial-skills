import os
import unittest
from engine_v10_1.v10_3_video_animator import VideoAnimatorV103
from engine_v10_1.v10_3_poster_svg import render_4k_poster, export_vector_svg_diagram
from engine_v10_1.v10_2_release_gate import probe_mp4_g05

class TestEngineV103FullPipeline(unittest.TestCase):
    def test_30fps_mp4_animation_and_g05_pass(self):
        assets_dir = "artifacts/file_generation/ttl=63d/intermediate/xiaoleng-industrial-assets-updated/assets"
        out_mp4 = "artifacts/file_generation/ttl=63d/output/engine_v10_3_demo.mp4"
        anim = VideoAnimatorV103(assets_dir, resolution="1080p", fps=30)
        res = anim.render_mp4_clip(
            out_mp4=out_mp4,
            duration_s=2.0,
            header_title="Engine V10.3.0 · 30fps 单向字节流实测",
            episode_tag="V10.3.0 · H.264",
            nodes=[
                {"device_id": "plc", "label": "现场 PLC", "state": "comm"},
                {"device_id": "gateway", "label": "边缘安全网关", "state": "running"},
                {"device_id": "mqtt_broker", "label": "EMQX 代理", "state": "running"},
            ],
            packet_label="01 03 00 00",
            subtitle="30fps 单向淡入淡出字节流 + 声波条 + 进度条，零黑屏直出 H.264",
            mode="channel",
            mascot_id="mascot_11",
        )
        self.assertEqual(res["frames"], 60)
        g05 = probe_mp4_g05(out_mp4)
        self.assertEqual(g05["status"], "PASS", f"G05 failed: {g05}")
        self.assertEqual(g05["codec"], "h264")
        self.assertEqual(g05["black_segments_ge_0_20s"], 0)

    def test_4k_poster_and_vector_svg_engine(self):
        assets_dir = "artifacts/file_generation/ttl=63d/intermediate/xiaoleng-industrial-assets-updated/assets"
        out_poster = "artifacts/file_generation/ttl=63d/output/poster_v10_3_4k_demo.png"
        out_svg = "artifacts/file_generation/ttl=63d/output/diagram_v10_3_demo.svg"
        nodes = [
            {"device_id": "plc", "label": "PLC 主站", "state": "comm"},
            {"device_id": "mqtt_broker", "label": "EMQX Broker", "state": "running"},
            {"device_id": "telegraf", "label": "Telegraf 采集", "state": "running"},
            {"device_id": "tsdb", "label": "TSDB 时序库", "state": "idle"},
        ]
        p_res = render_4k_poster(
            assets_root=assets_dir,
            out_png=out_poster,
            title="工业物联网数据采集四层标准架构",
            subtitle="PLC → EMQX → Telegraf → TSDB 端到端低延迟落地",
            scope="工业内网 VLAN 隔离 + 边缘 TLS 加密上云",
            references=["MQTT v5.0", "Telegraf v1.33.0", "小冷 V10.5.2 规范"],
            nodes=nodes,
            points=[
                "现场 PLC 留在内网工控 VLAN，严禁 502 直连公网",
                "边缘网关统一转 MQTT over TLS 双向认证上云",
                "Telegraf 插件化汇聚，按测点标签写入 TSDB 时序库",
                "全链路采用 V10.5.2 高清 2.5D 设备与 6 状态色值",
            ],
            spec="16x9_4k",
        )
        self.assertEqual(p_res["size"], (3840, 2160))
        svg_p = export_vector_svg_diagram(out_svg, "工业物联网采集拓扑原理图", nodes, "工业内网与边缘上云")
        self.assertTrue(os.path.exists(svg_p))
        self.assertIn("<svg", open(svg_p, encoding="utf-8").read())

if __name__ == "__main__":
    unittest.main()
