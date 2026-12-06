#!/usr/bin/env python3
"""
reference_modbus_v10.py — V10.3.5 Modbus 示范脚本（3 集全部通过严格门禁：4 镜 / 34-44s + 协议硬验算）
涵盖：
  - MB04: 真实 CRC16 验算 (C4 0B / 2B CD)、0109=265(倍率0.1得26.5℃)、规范异常码 03、校时广播
  - MB08: RS485 手拉手总线布线、各设备并联接入 A+/B-、首尾跨接 120Ω 电阻
  - MB15: 引擎按数值自动推导 16 位状态字灯珠（B15在左 B0在右）、寄存器数据量缩至 1/16
"""

import v10_engine as v10
import v10_protocol as proto

REQ_HEX = "01 03 00 00 00 02"
REQ_CRC = proto.crc16_modbus_hex(REQ_HEX)  # C4 0B
RSP_HEX = "01 03 04 01 09 00 00"
RSP_CRC = proto.crc16_modbus_hex(RSP_HEX)  # 2B CD
REGISTERS = proto.parse_fc03_exchange(f"{REQ_HEX} {REQ_CRC}", f"{RSP_HEX} {RSP_CRC}")

KW_AMBER = ["Modbus", "CRC16", "RS485", "120 欧", "01", "02", "03", "04", "00", "83", "5", "16", "小冷"]
KW_CYAN = ["手拉手", "并联接入", "二进制", "0101", "右移 N 位", "1/16", "点赞关注"]

EPISODES = [
    {
        "num": 4,
        "code": "MB04",
        "slug": "MB04_frame_exception_v10_3_5",
        "title": "04 一帧报文拆解与异常码广播",
        "cover_l1": "Modbus RTU",
        "cover_l2": "报文与异常码",
        "cover_sub": "报文拆解 · CRC16 · 00广播",
        "cover_mascot": "mascot_06.png",
        "next_preview": "Modbus RTU 与 CRC16 校验！",
        "scenes": [
            {
                "mode": "packet_blocks",
                "caption": "主站读取两格保持寄存器，回包 04 为四字节。首格 0109 是 265，倍率 0.1 时为 26.5 度！",
                "cfg": {
                    "title": "Modbus RTU 完整请求与响应逐字节拆解",
                    "mascot": "mascot_06.png",
                    "expected_bytes": [8, 9],
                    "communication": {"master_kind": "gateway", "slave_kind": "temp_sensor", "stage_notes": ["主站发送 8 字节请求", "从站解析 FC03 · 读取 2 个保持寄存器", "返回两格寄存器 · 首格 265 × 0.1 = 26.5℃（倍率示例）", "核对请求与响应帧尾 CRC16"]},
                    "rows": [
                        {
                            "label": f"主站请求（共 8 字节，CRC16 = {REQ_CRC}）：",
                            "bytes": 8,
                            "rtu_hex": f"{REQ_HEX} {REQ_CRC}",
                            "blocks": [
                                ("01", "站号 1B", 155, v10.CYAN),
                                ("03", "功能码 1B", 165, v10.EMERALD),
                                ("00 00", "起始址 2B", 215, v10.WHITE),
                                ("00 02", "读2格 2B", 215, v10.PURPLE),
                                (REQ_CRC, "CRC16 2B", 215, v10.AMBER),
                            ],
                        },
                        {
                            "label": f"从机响应（04 = 4 字节数据，CRC16 = {RSP_CRC}）：",
                            "bytes": 9,
                            "rtu_hex": f"{RSP_HEX} {RSP_CRC}",
                            "blocks": [
                                ("01", "站号 1B", 150, v10.CYAN),
                                ("03", "功能码 1B", 160, v10.EMERALD),
                                ("04", "4字节 1B", 150, v10.PURPLE),
                                *( (f"{value >> 8:02X} {value & 255:02X}", f"第{i+1}格 = {value}", 210, v10.EMERALD) for i,value in enumerate(REGISTERS) ),
                                (RSP_CRC, "CRC16 2B", 185, v10.AMBER),
                            ],
                        },
                    ],
                },
            },
            {
                "mode": "three_cards",
                "caption": "功能码 03 变 83 代表异常：01 非法功能码，02 非法地址，03 字段数据值不合法！",
                "cfg": {
                    "title": "回复 83 是啥错？规范异常码 01/02/03 速查",
                    "title_col": v10.RED,
                    "mascot": "mascot_13.png",
                    "cards": [
                        ("异常码 01", "非法功能码", "设备不支持该功能码", "核对仪表协议手册", v10.RED),
                        ("异常码 02", "非法数据地址", "起始地址或范围越界", "重点排查地址减 1", v10.AMBER),
                        ("异常码 03", "非法数据值", "报文请求字段值不合法", "如读数量超协议上限", v10.PURPLE),
                    ],
                },
            },
            {
                "mode": "dual_compare",
                "caption": "串行广播站号 00 只写不读，不返回响应；校时需设备支持，必要时逐站读回确认！",
                "cfg": {
                    "title": "站号 00 广播规则：仅用于群发写操作",
                    "title_col": v10.AMBER,
                    "mascot": "mascot_16.png",
                    "shake": True,
                    "left": {"head": "× 拿站号 00 去读数", "sub": "广播不返回响应，不适用于读取", "burst": "无响应!"},
                    "right": {"head": "✓ 站号 00 群发写参数", "sub": "设备支持时可校时或配置参数", "dev_label": "无需应答，不代表执行成功", "kind": "plc", "badge": "只写不读"},
                },
            },
            {"mode": "audible_outro", "caption": "报文、异常码记牢，关注小冷！"},
        ],
    },
    {
        "num": 8,
        "code": "MB08",
        "slug": "MB08_rs485_wiring_v10_3_5",
        "title": "08 一主二从：485总线并联接线",
        "cover_l1": "一主二从",
        "cover_l2": "485并联总线",
        "cover_sub": "手拉手总线布线 · 设备并联接入 · 跨接120Ω",
        "cover_mascot": "mascot_09.png",
        "next_preview": "串口服务器详解：透明传输还是转 Modbus TCP？",
        "scenes": [
            {
                "mode": "polling_bus",
                "caption": "一主二从怎么通？主站按 01、02 依次点名轮询，叫到谁谁回，半双工不冲突！",
                "cfg": {
                    "title": "一主二从：主站按站号顺序点名轮询",
                    "mascot": "mascot_09.png",
                    "master_label": "主站网关",
                    "master_badge": "主站",
                    "bubble": "按号轮询！",
                    "slaves": [
                        ("1号电表", "meter", v10.EMERALD, "站号01"),
                        ("2号温湿度", "sensor", v10.AMBER, "站号02"),
                    ],
                },
            },
            {
                "mode": "dual_compare",
                "caption": "两大死穴别碰：星型分支易信号反射，两台从站重号 01 会同时抢答撞包！",
                "cfg": {
                    "title": "× 两大接线死穴：星型分支 & 站号重号",
                    "title_col": v10.RED,
                    "mascot": "mascot_02.png",
                    "shake": True,
                    "left": {"head": "× 星型分支 + 重号 01", "sub": "信号反射叠加，两台同时抢答！", "burst": "撞包!"},
                    "right": {"head": "✓ 唯一站号 + 总线布线", "sub": "01/02/03 严格独立，按序应答", "dev_label": "稳定通信 ✓", "kind": "meter", "badge": "零冲突"},
                },
            },
            {
                "mode": "rs485_terminator",
                "caption": "规范布线：手拉手总线布线、各设备并联接入 A/B，首尾跨接 120 欧电阻！",
                "cfg": {
                    "title": "手拉手总线布线，各设备并联接入 + 跨接 120Ω ✓",
                    "mascot": "mascot_09.png",
                },
            },
            {"mode": "audible_outro", "caption": "学会标准 RS485 并联总线接线，点赞关注小冷看下集串口服务器！"},
        ],
    },
    {
        "num": 15,
        "code": "MB15",
        "slug": "MB15_bit_parsing_v10_3_5",
        "title": "15 一寄存器拆16个报警位",
        "cover_l1": "16 位拆位",
        "cover_l2": "状态字秒懂",
        "cover_sub": "高位B15在左 · 数值自动推导 · 数据量缩至1/16",
        "cover_mascot": "mascot_17.png",
        "next_preview": "Modbus Poll 三模式仿真实战，30 秒定责！",
        "scenes": [
            {
                "mode": "bit_matrix_16",
                "caption": "状态字读出十进制 5？高位在左变二进制 0101，刚好点亮 B0 运行与 B2 超温！",
                "cfg": {
                    "title": "状态字整数 5（0x0005）：引擎自动推导亮灯位",
                    "mascot": "mascot_17.png",
                    "value": 5,
                    "desc": "十进制 5 = B2(4) + B0(1)，由寄存器数值自动算位，绝不出错 ✓",
                    "bit_notes": {0: ("运行", v10.EMERALD), 2: ("超温", v10.RED)},
                },
            },
            {
                "mode": "dual_banners",
                "caption": "背熟拆位公式：右移 N 位再与 1！轻松从 16 位状态字提取任意一路报警！",
                "cfg": {
                    "title": "万能拆位口诀：( Value >> N ) & 1",
                    "mascot": "mascot_06.png",
                    "banners": [
                        {"tag_top": "公式", "tag_bot": "右移与1", "col": v10.AMBER,
                         "line1": "第 N 位状态 = ( 寄存器值 >> N ) & 1",
                         "line2": "例：(5 >> 2) & 1 = 1 → 瞬间判定 B2 超温报警！"},
                        {"tag_top": "实操", "tag_bot": "免手写", "col": v10.EMERALD,
                         "line1": "边缘网关直接配置 BOOL#0 到 BOOL#15",
                         "line2": "自动按位拆出 16 路布尔状态，零代码上线 ✓"},
                    ],
                },
            },
            {
                "mode": "three_cards",
                "caption": "相比 16 个寄存器存开关，压进 1 个状态字后寄存器数据量缩至 1/16！",
                "cfg": {
                    "title": "1 寄存器装 16 路状态：寄存器数据量缩至 1/16",
                    "title_col": v10.EMERALD,
                    "mascot": "mascot_19.png",
                    "cards": [
                        ("精简点位", "数据量缩至 1/16", "1 格替代 16 格", "显著减少寄存器占用", v10.EMERALD),
                        ("高位在左", "B15 在左 B0 在右", "按位序对照手册", "绝不把报警看反", v10.CYAN),
                        ("高频应用", "变频器/断路器状态", "运行/故障/合闸/跳闸", "全压在 1 个状态字里", v10.AMBER),
                    ],
                },
            },
            {"mode": "audible_outro", "caption": "数据解析四大坑全通关，点赞关注小冷下集看 Modbus Poll 实战！"},
        ],
    },
]

if __name__ == "__main__":
    v10.run_series_cli("Modbus", "xiaoleng_modbus_v10_3_5_ref", EPISODES, kw_amber=KW_AMBER, kw_cyan=KW_CYAN, total_eps=18)
