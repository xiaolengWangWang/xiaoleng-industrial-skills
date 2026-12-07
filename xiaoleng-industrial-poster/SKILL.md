---
name: xiaoleng-industrial-poster
description: 小冷工业技术 4K 知识海报与 SVG 原理图设计（V10.5.0 / Engine V10.0.4）。复用统一知识对象与 xiaoleng-industrial-assets V10.5.2 的 26 张 1024×1024 透明底 2.5D 设备图、新版深蓝网格背景及 6 状态色值，输出横版/竖版/方形三规格海报排版方案、SVG 原理图结构与本地渲染命令。
---
# 小冷 · 4K 知识海报与原理图 V10.5.0

与视频共用同一份 `KnowledgeObject`（单一知识源）和 `xiaoleng-industrial-assets` V10.5.2 的 `AssetManifest`，**严禁为了凑排版而删改技术数值、适用范围或参考来源**；知识稿、海报、原理图可独立交付。

## 1. 三规格标准画幅

| 规格 | 像素尺寸 | 典型用途 | 布局重心 |
|---|---|---|---|
| **横版（Landscape）** | `3840 × 2160`（16:9） | PPT 插图、B站/公众号头图、大屏展示 | 左右分栏：左拓扑/矩阵图，右核心要点与参数表 |
| **竖版（Portrait）** | `2160 × 3840`（9:16） | 手机长图、短视频图文封面、工控社群转发 | 上中下流式：顶标题 → 中原理图/报文 → 下易错点与依据 |
| **方形（Square）** | `2160 × 2160`（1:1） | 知识卡片、多图轮播首图 | 紧凑网格：顶部结论 + 中部核心对比卡 + 底部来源条 |

## 2. 强制完整度、素材分辨率与防溢出规则

1. **必备元素零缺失**：主标题、副标题、核心正文、适用范围（`scope`）、全部参考来源（`references`）必须完整呈现。
2. **严禁截断与缺字**：超出安全区域时，通过**缩小字号、精简冗余修饰词或拆分为多张系列海报**解决，禁止出现省略号截断、文字压线、越出画布边界或使用 Noto Sans CJK 缺失的特殊符号/上标。
3. **高清素材优先与缩放红线**：
   - 背景优先采用新版 [资产模块的背景图](https://github.com/xiaolengWangWang/xiaoleng-industrial-assets/blob/05232144e6f402274b6537ee74ac3306dee14ff9/blobs/3039fe22bb46a026195738b7b5d6ddeb97a0380bc719f6bf0fde7ac260e68f1b)（`1376×768` 深蓝工业网格），设备优先选用 `resolution_tier: hd_1024` 的 26 张 `1024×1024` 透明底 PNG。
   - 若 4K 海报中必须调用 `legacy` 旧版设备图（短边 `< 512px`），严格控制其在海报中的绘制尺寸（不超过原图 `1.5×`）或改用纯矢量 SVG 节点图标，防止 4K 输出发虚。
   - **企业交付模式**自动去除所有 `mascot_*` 立绘与小冷个人品牌角标。

## 3. SVG 原理图制作规范

- 制作技术原理图（或 Mermaid / SVG 源码）前，必须先逐项核对**协议字段、字节长度、方向箭头、拓扑连接关系与设备状态**（细则见 `references/svg_diagram_spec.md`），颜色语义对齐 `assets` V10.5.2 的 6 状态 Hex（正常 `#10B981`、通信 `#06B6D4`/`#F59E0B`、告警 `#F59E0B`、故障 `#EF4444`、离线 `#475569`）。
- 连线严禁穿越文字标签或设备图标主体；标注明确区分“逻辑示意”与“物理接线图”（如 RS485 总线终端电阻跨接两端、节点并联）。
- 在对话中若仅输出 SVG 源码或排版方案而未执行本地光栅化，必须明确标注“已输出源码/设计方案，未本地渲染 PNG”。

## 4. 本地渲染命令（在对应 Engine 运行目录执行）

```sh
export XIAOLENG_FONT_PATH="/path/to/NotoSansCJKsc-Bold.otf"
python scripts/v10_poster.py knowledge/modbus_data_areas.txt --out-dir ./posters
python scripts/v10_poster.py knowledge/kafka_partition.txt --out-dir ./posters
```

## 候选运行层交接（开发中）

不改变本 Skill 声明的历史 Engine 版本。新运行层采用 `schema_version: "1.0"` 的机器可校验契约；从仓库根目录运行 `python -m runtime.cli validate knowledge input.json`。总控四对象示例与交付边界见 [候选运行层指南](../docs/engine-boundary.md)。仅通过契约检查不等于技术事实或正式成片验收。
