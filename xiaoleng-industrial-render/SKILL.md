---
name: xiaoleng-industrial-render
description: 小冷工业技术视频分镜与动画编排（V10.6.3 / Engine V11.0.3）。消费 xiaoleng-industrial-assets V10.6.3（素材库 v1.3.0）的 65/65 全量 hd_1024 设备图、4 张高清背景（2720×1530 / 1530×2720）JSON 资产清单与 6 状态 Hex/动效参数，规划 3 档节奏、14 套动画模板、30fps 丝滑单向核心字节流、packet_blocks 报文布局、字形安全与 12 款统一透明底立绘安全区，并输出本地渲染配置与命令。
---
# 小冷 · 视频分镜与动画编排 V10.6.3

基于 `KnowledgeObject`、`xiaoleng-industrial-assets` V10.6.3（素材库 v1.3.0）产出的 `AssetManifest` JSON、口播与时间轴，产出可直接用于渲染的 `StoryboardSpec`、渲染参数与执行命令（对应 Engine V11.0.3）。

## 1. 三档时长与镜头节奏

| 档位 | 目标时长 | 镜头数 | 适用场景 |
|---|---|---|---|
| `fast` | 24–31 秒 | 3–4 镜 | 单个核心概念、单一功能码或高频误区快讲 |
| `standard` | 34–44 秒 | 4–5 镜 | 完整知识点：机制 + 报文/拓扑示例 + 易错点 + 总结 |
| `deep` | 60–120 秒 | 6–9 镜 | 完整协议交互、多设备联调、Telegraf/Kafka 端到端链路 |

- **片尾规则**：片尾镜头**唯一且必须位于最后**，建议 4–6 秒（默认 4–5 秒，实际配音时长优先）。
- **转场规则**：默认采用**硬切**，严禁字幕重叠产生双层重影；引擎 `episode` 仅在字幕之间的静默空隙执行羽化擦除转场（最长 `0.45s`，标题与章节条在中点整体切换，绝不混叠字幕或报文）；`custom_motion` 定制轨若在 `0.25s` 句间静音空档使用轻量叠化（`<= 0.22s`），须核验首尾帧无双层字幕残影。
- **帧率与流畅度**：默认采用 **30fps**，所有位移与呼吸律动使用三次缓动（`ease_in_out_cubic` / `smoothstep`）与平滑正弦曲线。

## 2. 分镜设计参考

归档模板参考包括 11 套基础叙事模板与 3 套工业模板：`device_showcase`（多设备聚焦）、`sequential_polling`（串行总线顺序轮询，站号 `1–247`，禁止广播 `0` 混入，超时站严禁虚假响应）、`register_matrix`（Modbus 四大逻辑数据区矩阵）。详表见 `references/storyboard_templates.md`。现行分镜 JSON 使用 `topology` 和 `outro`，每镜最多 8 个注册节点、一条口播；镜头支持可选 `fields` 字段详解与 `focus` 重点高亮字段，引擎自动渲染顶部章节进度条并在 `draft --poster` / `episode` 同步输出 `details_1.png` 等字段详解图；若配套运行 `export_svg`，节点 `display_name` 需符合 `max(4, box_width // 18)` 上限（1–8 节点对应 `94 / 45 / 29 / 21 / 16 / 13 / 10 / 9` 字符）。

- **深度定制原理动画模式（`custom_motion`）**：当 `deep` 剧集需呈现交互时序、字节拆包、抓包排错或队列对比时，复用 `runtime/custom_motion.py` 并对齐既有 `job.json` 与双轨 SRT；内置 **10 套**高密动画原语（4 套基础协议原语 `startup_stepper_ladder`、`byte_stream_unpack`、`dual_queue_vlan_compare`、`l3_barrier_jitter_ladder` + 6 套抓包诊断原语 `span_tap_mirror_compare`、`wireshark_filter_switcher`、`char_diff_hardware_rack`、`cycle_counter_delta_chart`、`split_status_led_diag`、`rta_wire_explode_rack`），并遵循 5 条 4K 防遮挡硬规（`LAYOUT_SAFETY_RULES`）与 `build_custom_motion_audit()` 标准验收记录。完整细则见 `references/custom_motion_4k.md`。

## 3. 全连线单向核心数据字节流与 6 状态渲染参数

- **设备缓入与单向淡入淡出（禁回弹）**：正常/通信设备按卡片序号错峰缓入（底部锚定缩放，保持设备名称与状态标签固定；`offline`/`fault` 节点不播放缓入）。每条通信连接线按相邻段序接力流动——「出发淡入 → 彗星拖尾滑行 → 发送/接收端口脉冲 + 目标设备表面扫光 → 淡出融入」，严禁流到终点后生硬跳回或回弹；故障或离线链路禁止播放传输动画；半双工轮询分请求与响应两段独立淡入淡出。
- **直接复用 `assets` V10.6.3 的 6 状态参数**：
  - `idle`：`#64748B` / 1.5px 实线；`running`：`#10B981` / 2px 实线 + `1.0x` 流向；`comm`：`#06B6D4` + `#F59E0B` 脉冲（`1.5 Hz`）；`alarm`：`#F59E0B` 呼吸闪烁（`1.2 Hz`）；`fault`：`#EF4444` 快闪（`2.0 Hz`）+ 红色虚线 `dash: 8,6`；`offline`：`#475569` 虚线 + `saturation: 0.15` / `opacity: 0.65`。
- **分段着色核心字节胶囊**：站号青色、核心寄存器数据字节金色、CRC 绿色、MBAP 长度/异常红或琥珀色，如 `[01 | 03 | 04 | 01 F4 | 00 7D | 7A 1C]`。
- **`packet_blocks` 与四阶段通信**：按实际字形分配宽度，字段与注释严禁越界；`communication` 按请求发送 → 从站解析 → 响应返回 → CRC 校验四阶段演示，明确为原理示意而非现场实测抓包。

## 4. 字形安全、多背景适配、立绘安全区与素材缩放红线

- **零缺字、等宽回退与自然不断词红线**：在 Noto Sans CJK SC Bold 字体下**严禁使用缺失字形的 Unicode 特殊符号与上标**（如 `✗`、`✕`、`⁵`、`⁻`、`⁶`、`¹`、`²`），统一改用 `×`、`✓`、`2^5`、`-3.37e-11`、`2.89e-06` 或纯矢量图元。**等宽字体绘制任何文本前必须经 `runtime.fonts.pick_font()` 检测 cmap（含中文或未覆盖字符自动回退 CJK）**，且自定义渲染须启用 `GlyphAuditDraw` 对全片所有实际绘制调用做运行时零缺字审计（`assert_zero_missing()`）。Engine V11.0.3 的 `fit_text` 保护英文/数字/十六进制完整词不断行，`balance_two_lines` 优先在句读标点切行并保护展开十六进制串（`零 X ...`）及高频工业中英短语（显示轨 `<= 24`、隐藏配音轨 `<= 32`），同时自动选择 `.ttc`/`.otc` 简体字面（可用 `--font-index` 覆写）。
- **多背景分镜匹配（cover 居中裁切，禁拉伸）**：频道封面 `cover_bg_industrial_16x9.jpg`、正文主舞台 `stage_bg_dark_grid_16x9.jpg`、企业交付 `enterprise_bg_clean_16x9.jpg`（均为 `2720×1530`），竖版画面/封面 `poster_bg_vertical_9x16.jpg`（`1530×2720`）。
- **12 款统一透明底立绘落位（零黑底依赖）**：`mascot_01.png`–`mascot_12.png` 已统一为 `640×880` RGBA 透明 PNG（`bottom_pad = 24px`、`top_pad = 76px`），**直接 Alpha 叠加即可，不再需要旧版 `.jpg` 边缘 Flood-Fill**。1080p 画布固定落位于右下角：`max_height_px <= 195`（宽度 `<= 142px`）、`bottom_y = 1062`、`right_x = 1880`，与主舞台底边（`y2 <= 855`）保留 `>= 12px` 间距；口播激活时配 3 格青色声波条；企业模式强制 `mascot: null`。
- **设备分辨率与视觉体量补偿**：现行 65 条设备记录（62 个独立 PNG + 3 个兼容别名 `mobile`/`pc`/`sensor`）已全部升级为 `hd_1024`（`1024×1024` RGBA，零 `legacy`），严禁别名与主 ID 同屏重复；**4 款细长/1U 设备**（`temp_sensor`、`makeup_pump`、`serial_server_rack`、`core_switch_rack`，不透明占比 `14.8%–19.7%`）建议按非透明外接框裁边或额外放大 `1.25×–1.45×`。若自定义目录混入 `legacy` 低清图（短边 `< 512px`），缩放严禁超过原图 `1.5×` 并在配置中保留 `needs_upscale_caution: true`。
- **原生 4K（`S=2`）缩放与编码口径（G08/G09）**：逻辑 `1920×1080` 直绘 1440p/4K 时使用 `ScaledDraw`（`textlength() / scale` 防高亮偏移）、`resize_aspect_fit()`（禁 `Image.thumbnail()`）与 `ScaleAuditTracker` 记录设备/立绘及背景的 `max_scale`；`>= 2160` 编码统一附带 `H.264 High@L5.1`（`yuv420p`、`+faststart`），并导出 `1:1` 原像素切片核验锐度；图源仍按注册表如实分级（`hd_1024` 非原生 `2048×2048` 4K 重绘）。

## 5. 默认运行入口

从仓库根目录执行。先准备 Python 依赖、FFmpeg、FFprobe 和中文字体。

```sh
python -m runtime.cli validate storyboard storyboard.json
python -m runtime.cli validate job job.json --assets-root /path/to/assets
python -m runtime.cli episode job.json --assets-root /path/to/assets --font /path/to/NotoSansCJK-Bold.ttc --out build/episode
# 使用在线默认恢复目录时可省略 --assets-root；如需手动指定 TTC 字面索引，附加 --font-index 2
python -m runtime.cli inspect build/episode
```

分镜和任务文件分别使用对应 Schema。色彩、状态与拓扑设计由分镜规范约束，运行层可执行字段以 [Schema](../schemas) 和 [示例任务](../examples/modbus_fc03_draft.json) 为准。
