#!/usr/bin/env python3
"""
template_series_v10.py — V10.3.5 声明式新系列示范模板（MQTT 首集，满足 4 镜 / 34-44s 与 OASIS 规范表述）
"""

import v10_engine as v10

KW_AMBER = ["MQTT", "2 字节", "PLC", "TCP", "Keep Alive", "小冷"]
KW_CYAN = ["Broker", "Topic", "HTTP", "发布与订阅", "点赞关注"]

EPISODES = [
    {
        "num": 1,
        "code": "MQ01",
        "slug": "MQ01_mqtt_v10_3_5_demo",
        "title": "01 MQTT发布与订阅核心原理",
        "cover_l1": "MQTT 核心",
        "cover_l2": "发布与订阅",
        "cover_sub": "Broker按Topic分发 · 固定报头最小2字节",
        "cover_mascot": "mascot_15.png",
        "next_preview": "MQTT Topic 主题分层与 + / # 通配符！",
        "scenes": [
            {
                "mode": "hub_orbit",
                "caption": "记住核心架构：MQTT 采用发布与订阅模式，设备发给 Broker，按 Topic 分发！",
                "cfg": {
                    "title": "MQTT 架构：发布与订阅（Pub / Sub）",
                    "mascot": "mascot_15.png",
                    "bubble": "发布+订阅！",
                    "hub_title": "Broker",
                    "hub_sub": "Topic 分发",
                    "devices": [
                        ("传感器 PUB", "sensor", v10.CYAN, "发布"),
                        ("网关 PUB", "plc", v10.AMBER, "发布"),
                        ("大屏 SUB", "cloud", v10.EMERALD, "订阅"),
                        ("数仓 SUB", "db", v10.PURPLE, "订阅"),
                    ],
                },
            },
            {
                "mode": "dual_banners",
                "caption": "MQTT 固定报头最小 2 字节，协议开销较小，并靠 Keep Alive 检测在线状态！",
                "cfg": {
                    "title": "固定报头最小 2 字节 · 协议开销较小",
                    "mascot": "mascot_06.png",
                    "banners": [
                        {
                            "tag_top": "文本协议", "tag_bot": "HTTP", "col": v10.AMBER,
                            "line1": "每次请求携带完整文本头部，高频短包开销较大",
                            "line2": "更适合接口调用，弱网高频推送较耗带宽",
                        },
                        {
                            "tag_top": "轻量协议", "tag_bot": "MQTT", "col": v10.EMERALD,
                            "line1": "固定报头最小 2 字节（业务报文另含主题与负载）",
                            "line2": "基于 TCP 长连接，靠 Keep Alive 检测在线状态 ✓",
                        },
                    ],
                },
            },
            {
                "mode": "dual_compare",
                "caption": "多系统直连增加 PLC 通信负载，换网关发给 Broker 按 Topic 分发更解耦！",
                "cfg": {
                    "title": "多系统直连增加负载 vs Broker 解耦分发",
                    "mascot": "mascot_13.png",
                    "shake": True,
                    "left": {
                        "head": "× 多系统直连 PLC",
                        "sub": "多路轮询叠加，增加 PLC 通信负载",
                        "burst": "高负载!",
                    },
                    "right": {
                        "head": "✓ 经 Broker 按 Topic 分发",
                        "sub": "边缘采集一次，多端按需订阅解耦",
                        "dev_label": "按需分发 ✓",
                        "kind": "cloud",
                        "badge": "1883",
                    },
                },
            },
            {
                "mode": "audible_outro",
                "caption": "搞懂发布与订阅不迷路，点赞关注小冷看下集 Topic 通配符！",
            },
        ],
    },
]

if __name__ == "__main__":
    v10.run_series_cli("MQTT & EMQX", "xiaoleng_mqtt_demo", EPISODES, kw_amber=KW_AMBER, kw_cyan=KW_CYAN, total_eps=15)
