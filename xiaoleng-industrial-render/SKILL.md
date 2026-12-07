---
name: xiaoleng-industrial-render
description: 小冷工业技术视频分镜与动画编排（V10.6.0 / Engine V11.0.0）。消费 xiaoleng-industrial-assets V10.6.0 的 JSON 资产清单与 6 状态 Hex/动效参数，规划 3 档节奏、14 套动画模板、30fps 丝滑单向核心字节流、packet_blocks 报文布局、字形安全与 12 款统一透明底立绘安全区，并输出本地渲染配置与命令。
---
# 小冷 · 视频分镜与动画编排 V10.6.0

基于 `KnowledgeObject`、`xiaoleng-industrial-assets` V10.6.0 产出的 `AssetManifest` JSON、口播与时间轴，产出可直接用于渲染的 `StoryboardSpec`、渲染参数与执行命令（对应 Engine V11.0.0）。

## 1. 三档时长与镜头节奏

| 档位 | 目标时长 | 镜头数 | 适用场景 |
|---|---|---|---|
| `fast` | 24–31 秒 | 3–4 镜 | 单个核心概念、单一功能码或高频误区快讲 |
| `standard` | 34–44 秒 | 4–5 镜 | 完整知识点：机制 + 报文/拓扑示例 + 易错点 + 总结 |
| `deep` | 60–120 秒 | 6–9 镜 | 完整协议交互、多设备联调、Telegraf/Kafka 端到端链路 |

- **片尾规则**：片尾镜头**唯一且必须位于最后**，建议 4–6 秒（默认 4–5 秒，实际配音时长优先）。
- **转场规则**：镜头切换一律采用**硬切**，严禁叠化过渡，防止双层字幕重影。
- **帧率与流畅度**：默认采用 **30fps**，所有位移与呼吸律动使用三次缓动（`ease_in_out_cubic`）与平滑正弦曲线。

## 2. 分镜设计参考

归档模板参考包括 11 套基础叙事模板与 3 套工业模板：`device_showcase`（多设备聚焦）、`sequential_polling`（串行总线顺序轮询，站号 `1–247`，禁止广播 `0` 混入，超时站严禁虚假响应）、`register_matrix`（Modbus 四大逻辑数据区矩阵）。详表见 `references/storyboard_templates.md`。现行分镜 JSON 使用 `topology` 和 `outro`，每镜最多 8 个注册节点、一条口播。

## 3. 全连线单向核心数据字节流与 6 状态渲染参数

- **单向淡入淡出（禁回弹）**：每条连接线上的报文胶囊与光球须按「出发淡入（`0→0.14`）→ 彗星拖尾滑行 → 入端淡出融入目标设备（`0.86→1.0`）」单向流动，严禁流到终点后生硬跳回或回弹；半双工轮询分请求与响应两段独立淡入淡出。
- **直接复用 `assets` V10.6.0 的 6 状态参数**：
  - `idle`：`#64748B` / 1.5px 实线；`running`：`#10B981` / 2px 实线 + `1.0x` 流向；`comm`：`#06B6D4` + `#F59E0B` 脉冲（`1.5 Hz`）；`alarm`：`#F59E0B` 呼吸闪烁（`1.2 Hz`）；`fault`：`#EF4444` 快闪（`2.0 Hz`）+ 红色虚线 `dash: 8,6`；`offline`：`#475569` 虚线 + `saturation: 0.15` / `opacity: 0.65`。
- **分段着色核心字节胶囊**：站号青色、核心寄存器数据字节金色、CRC 绿色、MBAP 长度/异常红或琥珀色，如 `[01 | 03 | 04 | 01 F4 | 00 7D | 7A 1C]`。
- **`packet_blocks` 与四阶段通信**：按实际字形分配宽度，字段与注释严禁越界；`communication` 按请求发送 → 从站解析 → 响应返回 → CRC 校验四阶段演示，明确为原理示意而非现场实测抓包。

## 4. 字形安全、12 款统一透明立绘安全区与素材缩放红线

- **零缺字红线（防豆腐块）**：在 Noto Sans CJK SC Bold 字体下**严禁使用缺失字形的 Unicode 特殊符号与上标**（如 `✗`、`✕`、`⁵`、`⁻`、`⁶`、`¹`、`²`），统一改用 `×`、`✓`、`2^5`、`-3.37e-11`、`2.89e-06` 等标准工程字符；渲染前须用 `fontTools` 扫描确认缺字数为 0。
- **12 款统一透明底立绘落位（零黑底依赖）**：`mascot_01.png`–`mascot_12.png` 已统一为 `640×880` RGBA 透明 PNG（`bottom_pad = 24px`、`top_pad = 76px`），**直接 Alpha 叠加即可，不再需要旧版 `.jpg` 边缘 Flood-Fill**。1080p 画布固定落位于右下角：`max_height_px <= 195`（宽度 `<= 142px`）、`bottom_y = 1062`、`right_x = 1880`，与主舞台底边（`y2 <= 855`）保留 `>= 12px` 间距；口播激活时配 3 格青色声波条；企业模式强制 `mascot: null`。
- **设备分辨率与缩放保护**：优先选用 `hd_1024`（26 张 `1024×1024` 设备图）；若镜头用到 `legacy` 旧图（短边 `< 512px`），缩放倍数严禁超过原图 `1.5×` 并在配置中保留 `needs_upscale_caution: true`。
- **画布诚实说明（G08/G09）**：现行运行层支持原生 1080p、1440p 和 4K 画布。图源仍按注册表如实分级，逐帧测量与人工视觉复核共同支撑成片验收。

## 5. 默认运行入口

从仓库根目录执行。先准备 Python 依赖、FFmpeg、FFprobe 和中文字体。

```sh
python -m runtime.cli validate storyboard storyboard.json
python -m runtime.cli validate job job.json
python -m runtime.cli episode job.json --font /path/to/NotoSansCJKsc-Bold.otf --out build/episode
python -m runtime.cli inspect build/episode
```

分镜和任务文件分别使用对应 Schema。色彩、状态与拓扑设计由分镜规范约束，运行层可执行字段以 [Schema](../schemas) 和 [示例任务](../examples/modbus_fc03_draft.json) 为准。
