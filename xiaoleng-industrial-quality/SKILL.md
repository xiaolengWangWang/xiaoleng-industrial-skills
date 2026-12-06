---
name: xiaoleng-industrial-quality
description: 小冷工业技术质量验收与发布门禁（V10.4.1 / Engine V10.0.4）。执行 G01–G11 十一项强制视频质量门禁核查（含缺字方块扫描与立绘零压边复核）、七项权重 100 分人工评审表、SHA256 绑定记录与发布放行裁决。
---
# 小冷 · 质量验收与发布门禁 V10.4.1

负责对知识稿、分镜、SRT、海报与成片执行全链路门禁审查。完整条款与评审记录模板见 `references/quality_standard.md`。

## 1. 核心裁决原则

1. **100 分是工程目标，不是自动认证**：单元测试通过或脚本零报错不等于成品 100 分；所有权重项均需真实证据与人工复核。
2. **四态诚实标记**：对 `G01–G11` 逐项如实标记 `PASS` / `FAIL` / `NOT_RUN` / `NOT_APPLICABLE`。
3. **正式有声成片放行红线**：
   - 存在任何 `FAIL`、`NOT_RUN` 或缺失证据，**禁止标记为 100 分正式发布**。
   - 未提供真实授权配音时仅可标为 `silent_srt`，音频项计 0 分；异常黑屏 `>= 0.20s` 一律拒绝。
   - 剪映导出成品优先使用 **`MP4 (H.264)`**（避免超大 `.mov` 导致平台二压劣化或超出审核文件体积限制）。

## 2. 十一项强制门禁速览（G01–G11）

| 编号 | 门禁名称 | 基线状态 | 核查焦点 |
|---|---|---|---|
| **G01** | 工业协议自动校验 | 已实现 | CRC、MBAP、IEEE 754、位宽/权限、拓扑与官方版本一致 |
| **G02** | 正文视觉与字形安全 | 已实现 | **强制零缺字方块（Tofu）扫描**（禁用上标与缺字符号）、**右下角立绘零压边复核**、无截断遮挡 |
| **G03** | 字幕完整性与时间轴 | 已实现 | `_display.srt` / `_tts.srt` 时间单调零重叠、`<= 2` 行、防误读核验 |
| **G04** | 通信方向与丝滑流动 | 已实现 | 单向淡入淡出字节流无回弹、方向准确、读不改值、无假响应 |
| **G05** | 视频解码与黑屏检测 | 已实现 | FFprobe 规格核对 + FFmpeg 全片解码 + 黑屏 `< 0.20s` |
| **G06** | 综合评分与哈希绑定 | 已实现 | 七项权重人工评分 + 证据 + MP4/SRT SHA256 绑定 |
| **G07–G11** | 高清重绘/原生4K/全帧碰撞/逐词对齐/全系列重制 | 待完善 | 未完成项严禁标为通过 |

## 3. 七项加权评分

`technical_accuracy`（25%）+ `cover_brand`（10%）+ `body_visual`（20%）+ `animation`（15%）+ `subtitle`（10%）+ `video_encoding`（10%）+ `audio`（10%）。

## 4. 本地复核命令

```bash
python scripts/v10_release.py video.mp4 video.srt --out release_report.json
python scripts/v10_release.py video.mp4 video.srt --review review.txt --out release_report.json
```
