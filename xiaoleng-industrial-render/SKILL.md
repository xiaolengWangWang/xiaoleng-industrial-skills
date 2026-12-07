---
name: xiaoleng-industrial-render
description: 小冷工业技术视频分镜与动画编排（V10.5.0 / Engine V10.0.4）。消费 xiaoleng-industrial-assets V10.5.2 的 JSON 资产清单与 6 状态 Hex/动效参数，规划 3 档节奏、14 套动画模板、30fps 丝滑单向核心字节流、packet_blocks 报文布局、字形安全与 12 款统一透明底立绘安全区，并输出本地渲染配置与命令。
---
# 小冷 · 视频分镜与动画编排 V10.5.0

基于 `KnowledgeObject`、`xiaoleng-industrial-assets` V10.5.2 产出的 `AssetManifest` JSON、口播与时间轴，产出可直接用于渲染的 `StoryboardSpec`、渲染参数与执行命令（对应 Engine V10.0.4）。

## 1. 三档时长与镜头节奏

| 档位 | 目标时长 | 镜头数 | 适用场景 |
|---|---|---|---|
| `fast` | 24–31 秒 | 3–4 镜 | 单个核心概念、单一功能码或高频误区快讲 |
| `standard` | 34–44 秒 | 4–5 镜 | 完整知识点：机制 + 报文/拓扑示例 + 易错点 + 总结 |
| `deep` | 60–120 秒 | 6–9 镜 | 完整协议交互、多设备联调、Telegraf/Kafka 端到端链路 |

- **片尾规则**：片尾镜头**唯一且必须位于最后**，建议 4–6 秒（默认 4–5 秒，实际配音时长优先）。
- **转场规则**：镜头切换一律采用**硬切**，严禁叠化过渡，防止双层字幕重影。
- **帧率与流畅度**：默认采用 **30fps**，所有位移与呼吸律动使用三次缓动（`ease_in_out_cubic`）与平滑正弦曲线。

## 2. 14 套动画模板体系

支持 11 套基础叙事模板与 3 套注册式通用工业模板：`device_showcase`（多设备聚焦）、`sequential_polling`（串行总线顺序轮询，站号 `1–247`，禁止广播 `0` 混入，超时站严禁虚假响应）、`register_matrix`（Modbus 四大逻辑数据区矩阵）。详表见 `references/storyboard_templates.md`。

## 3. 全连线单向核心数据字节流与 6 状态渲染参数

- **单向淡入淡出（禁回弹）**：每条连接线上的报文胶囊与光球须按「出发淡入（`0→0.14`）→ 彗星拖尾滑行 → 入端淡出融入目标设备（`0.86→1.0`）」单向流动，严禁流到终点后生硬跳回或回弹；半双工轮询分请求与响应两段独立淡入淡出。
- **直接复用 `assets` V10.5.2 的 6 状态参数**：
  - `idle`：`#64748B` / 1.5px 实线；`running`：`#10B981` / 2px 实线 + `1.0x` 流向；`comm`：`#06B6D4` + `#F59E0B` 脉冲（`1.5 Hz`）；`alarm`：`#F59E0B` 呼吸闪烁（`1.2 Hz`）；`fault`：`#EF4444` 快闪（`2.0 Hz`）+ 红色虚线 `dash: 8,6`；`offline`：`#475569` 虚线 + `saturation: 0.15` / `opacity: 0.65`。
- **分段着色核心字节胶囊**：站号青色、核心寄存器数据字节金色、CRC 绿色、MBAP 长度/异常红或琥珀色，如 `[01 | 03 | 04 | 01 F4 | 00 7D | 7A 1C]`。
- **`packet_blocks` 与四阶段通信**：按实际字形分配宽度，字段与注释严禁越界；`communication` 按请求发送 → 从站解析 → 响应返回 → CRC 校验四阶段演示，明确为原理示意而非现场实测抓包。

## 4. 字形安全、12 款统一透明立绘安全区与素材缩放红线

- **零缺字红线（防豆腐块）**：在 Noto Sans CJK SC Bold 字体下**严禁使用缺失字形的 Unicode 特殊符号与上标**（如 `✗`、`✕`、`⁵`、`⁻`、`⁶`、`¹`、`²`），统一改用 `×`、`✓`、`2^5`、`-3.37e-11`、`2.89e-06` 等标准工程字符；渲染前须用 `fontTools` 扫描确认缺字数为 0。
- **12 款统一透明底立绘落位（零黑底依赖）**：`mascot_01.png`–`mascot_12.png` 已统一为 `640×880` RGBA 透明 PNG（`bottom_pad = 24px`、`top_pad = 76px`），**直接 Alpha 叠加即可，不再需要旧版 `.jpg` 边缘 Flood-Fill**。1080p 画布固定落位于右下角：`max_height_px <= 195`（宽度 `<= 142px`）、`bottom_y = 1062`、`right_x = 1880`，与主舞台底边（`y2 <= 855`）保留 `>= 12px` 间距；口播激活时配 3 格青色声波条；企业模式强制 `mascot: null`。
- **设备分辨率与缩放保护**：优先选用 `hd_1024`（26 张 `1024×1024` 设备图）；若镜头用到 `legacy` 旧图（短边 `< 512px`），缩放倍数严禁超过原图 `1.5×` 并在配置中保留 `needs_upscale_caution: true`。
- **画布诚实说明（G08/G09）**：基础画布为 1080P，1440P/4K 导出属放大输出而非原生高分渲染；全帧碰撞与原生高清画布仍待完善。

## 5. 本地执行命令模板（在还原后的 Engine V10.0.4 运行目录执行）

```sh
python3 -m runtime.asset_store
python3 imports/v10.3.5/assemble-runtime.py --check
python3 imports/v10.3.5/assemble-runtime.py --out ../xiaoleng-runtime-v10.3.5
export XIAOLENG_FONT_PATH="/path/to/NotoSansCJKsc-Bold.otf"
python scripts/reference_modbus_intro_v10.py --preview-only --out-dir ./out
python scripts/template_series_v10.py --preview-only --out-dir ./out
python scripts/template_series_v10.py --fps 30 --resolution 1440p --out-dir ./out
```

## 候选运行层交接（开发中）

不改变本 Skill 声明的历史 Engine 版本。新运行层采用 `schema_version: "1.0"` 的机器可校验契约；从仓库根目录运行 `python -m runtime.cli validate storyboard input.json`。总控四对象示例与交付边界见 [候选运行层指南](../docs/engine-boundary.md)。仅通过契约检查不等于技术事实或正式成片验收。
