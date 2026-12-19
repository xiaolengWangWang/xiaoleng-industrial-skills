---
name: xiaoleng-industrial-poster
description: 小冷工业技术 4K 知识海报与 SVG 原理图设计（V10.6.3 / Engine V11.0.3）。复用统一知识对象与 xiaoleng-industrial-assets V10.6.3（素材库 v1.3.0）的 65/65 全量 1024×1024 透明底 2.5D 设备图、4 张高清工业背景（2720×1530 / 1530×2720）及 6 状态色值，输出横版/竖版/方形三规格海报排版方案、SVG 原理图结构与本地渲染命令。
---
# 小冷 · 4K 知识海报与原理图 V10.6.3

与视频共用同一份 `KnowledgeObject`（单一知识源）和 `xiaoleng-industrial-assets` V10.6.3（素材库 v1.3.0）的 `AssetManifest`，**严禁为了凑排版而删改技术数值、适用范围或参考来源**；知识稿、海报、原理图可独立交付。

## 1. 三规格标准画幅与背景匹配

不同画幅统一采用 **cover 居中裁切适配**，严禁非等比拉伸。

| 规格 | 像素尺寸 | 推荐背景（素材库 v1.3.0） | 典型用途 | 布局重心 |
|---|---|---|---|---|
| **横版（Landscape）** | `3840 × 2160`（16:9） | 频道：`cover_bg_industrial_16x9.jpg` 或 `stage_bg_dark_grid_16x9.jpg`（`2720×1530`）；企业：`enterprise_bg_clean_16x9.jpg`（`2720×1530`） | PPT 插图、B站/公众号头图、大屏展示 | 左右分栏：左拓扑/矩阵图，右核心要点与参数表 |
| **竖版（Portrait）** | `2160 × 3840`（9:16） | `poster_bg_vertical_9x16.jpg`（`1530×2720`；Engine V11.0.3 频道模式配置 `cover` 或 `stage` 横版背景时均自动切用） | 手机长图、短视频图文封面、工控社群转发 | 上中下流式：顶标题 → 中原理图/报文 → 下易错点与依据 |
| **方形（Square）** | `2160 × 2160`（1:1） | 按 cover 居中裁切上述 `2720×1530` 或 `1530×2720` 高清背景 | 知识卡片、多图轮播首图 | 紧凑网格：顶部结论 + 中部核心对比卡 + 底部来源条 |

- **字段详解图（`details_1.png` 等）**：`draft --poster` 与 `episode` 共用 `render_poster_set()`。当分镜 `shots[]` 包含 `fields` 字段说明时，按原镜头序号汇总生成字段详解图（每页最多 5 个镜头，支持 `focus` 高亮强调）；字段与报文均由作者提供，渲染器不自行推断协议含义。

## 2. 强制完整度、素材分辨率与防溢出规则

1. **必备元素零缺失与去重编号**：主标题（`≤ 60`）、副标题、核心正文（`points` 勿手写前导序号；Engine V11.0.3 `render_poster()` 通过 `strip_leading_point_index()` 自动剥离冗余 `1.`/`2、`/`（3）` 并保留 `1.5 ms` 等小数）、适用范围（`scope ≤ 85`）、全部参考来源（`references`）必须完整呈现。
2. **严禁截断与缺字**：超出安全区域时，通过**缩小字号、精简冗余修饰词或拆分为多张系列海报**解决，禁止出现省略号截断、文字压线、越出画布边界或使用 Noto Sans CJK 缺失的特殊符号/上标。
3. **全量高清素材与缩放红线**：
   - 4 张背景均登记在 `xiaoleng-industrial-assets`（`2720×1530` 横版 3 张、`1530×2720` 竖版 1 张），65 条设备记录（62 个独立 PNG + 3 个兼容别名 `mobile`/`pc`/`sensor`）已全部达到 `resolution_tier: hd_1024`（`1024×1024` 透明底 PNG），严禁别名与对应主 ID 同图重复。
   - **细长与 1U 设备视觉补偿**：`temp_sensor`、`makeup_pump`、`serial_server_rack`、`core_switch_rack` 不透明占比偏低（`14.8%–19.7%`），排版时按非透明外接框裁边或额外放大 `1.25×–1.45×`，避免在 4K 画面中偏小。
   - 若自定义素材目录中存在 `legacy` 低清设备图（短边 `< 512px`），严格控制绘制尺寸不超过原图 `1.5×` 或改用纯矢量 SVG 节点图标；对外不得将 `1024×1024` 设备图宣称为原生 `2048×2048` 4K 重绘。
   - **企业交付模式**优先选用 `enterprise_bg_clean_16x9.jpg`，自动去除所有 `mascot_*` 立绘与小冷个人品牌角标。

## 3. SVG 原理图制作规范

- 制作技术原理图（或 Mermaid / SVG 源码）前，必须先逐项核对**协议字段、字节长度、方向箭头、拓扑连接关系与设备状态**（细则见 `references/svg_diagram_spec.md`），颜色语义对齐 `assets` V10.6.3 的 6 状态 Hex（正常 `#10B981`、通信 `#06B6D4`/`#F59E0B`、告警 `#F59E0B`、故障 `#EF4444`、离线 `#475569`）。
- 连线严禁穿越文字标签或设备图标主体；非连通正交跨线须绘制**跨线桥弧 + `#0B1629` 断口光晕**，压在分界线上的标签须加**不透明深色胶囊底罩**；标注明确区分“逻辑示意”与“物理接线图”（如 RS485 总线终端电阻跨接两端、节点并联）。
- 自动导出 `export_svg` 字符硬上限：`title ≤ 60`、`scope ≤ 85`、节点 `display_name` 随 1–8 节点分别 `≤ 94 / 45 / 29 / 21 / 16 / 13 / 10 / 9` 字符；精修版 1920×1080 SVG 导出 4K PNG 走矢量 PDF（`960×540 pt`）× `scale = 4.0` 无重采样路径；离线受限环境若无头 Chromium/Chrome 挂起，直接改用 `weasyprint` 生成矢量 PDF 再由 `pypdfium2`（`scale = 4.0`）栅格化（详规见 `references/svg_diagram_spec.md`）。
- 在对话中若仅输出 SVG 源码或排版方案而未执行本地光栅化，必须明确标注“已输出源码/设计方案，未本地渲染 PNG”。

## 4. 默认运行入口

从仓库根目录通过现行引擎生成三规格 PNG（含可选 `details_*.png` 字段详解图）、SVG 原理图、双轨字幕和清单。海报用完整的四对象任务，输入采用 `silent_srt`。

```sh
python -m runtime.cli validate job job.json --assets-root /path/to/assets
python -m runtime.cli draft job.json --poster --assets-root /path/to/assets --font /path/to/NotoSansCJK-Bold.ttc --out build/posters
# 在线默认素材目录可省略 --assets-root；.ttc 自动选简体字面，必要时可附加 --font-index
```

渲染后逐张检查图文完整性、缩放和安全区域。[运行层指南](../docs/engine-boundary.md)
