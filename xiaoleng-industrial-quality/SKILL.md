---
name: xiaoleng-industrial-quality
description: 小冷工业技术质量验收与发布门禁（V10.6.0 / Engine V11.0.0）。执行 G01–G11 十一项强制视频质量门禁核查（含缺字方块扫描、12 款统一透明底立绘零压边复核、hd_1024 与 legacy 分辨率诚实核验及企业模式零品牌断言）、七项权重 100 分人工评审表、SHA256 绑定记录与发布放行裁决。
---
# 小冷 · 质量验收与发布门禁 V10.6.0

负责对知识稿、素材清单、分镜、SRT、海报与成片执行全链路门禁审查。完整条款与评审记录模板见 `references/quality_standard.md`，历史防线见 `references/audit_a01_a12.md`。

## 1. 核心裁决原则与四类记录分离

1. **100 分是工程目标，不是自动认证**：单元测试通过或脚本零报错不等于成品 100 分；所有权重项均需真实证据与人工复核。
2. **四类记录分别管理（互不替代）**：**仓库 CI 检查**（`validate_skills.py` / `audit_assets.py` / `unittest`）、**引擎回归测试**（现行运行层测试和历史复跑）、**分镜预览**、**成片人工评审**须分别记录，不可拿前序检查冒充成片验收。
3. **四态诚实标记**：对 `G01–G11` 逐项如实标记 `PASS` / `FAIL` / `NOT_RUN` / `NOT_APPLICABLE`。
4. **正式有声成片放行红线**：
   - 存在任何 `FAIL`、`NOT_RUN` 或缺失证据，**禁止标记为 100 分正式发布**。
   - 未提供真实授权配音时仅可标为 `silent_srt`，音频项计 0 分；有声成片须复核真实逐句音频与实际响度；异常黑屏 `>= 0.20s` 一律拒绝。
   - **企业模式零品牌断言**：`mode == "enterprise"` 时必须校验 `mascot == null` 且画面无任何小冷角标/个人口播引导。
   - 剪映导出成品优先使用 **`MP4 (H.264)`**，并用成品 MP4 和 SRT 的 SHA-256 绑定审核记录。

## 2. 十一项强制门禁速览（G01–G11）

| 编号 | 门禁名称 | 基线状态 | 核查焦点 |
|---|---|---|---|
| **G01** | 工业协议自动校验 | 已实现 | CRC、MBAP、IEEE 754、位宽/权限、拓扑与官方版本一致，与分镜及字幕复用同一知识依据 |
| **G02** | 正文视觉与字形安全 | 已实现 | **强制零缺字方块（Tofu）扫描**、**12 款透明底立绘零压边复核**（`height <= 195px`，距卡片 `>= 12px`）、`legacy` 图缩放 `<= 1.5×`、无截断遮挡 |
| **G03** | 字幕完整性与时间轴 | 已实现 | `_display.srt` / `_tts.srt` 时间单调零重叠、`<= 2` 行、防误读核验 |
| **G04** | 通信方向与丝滑流动 | 已实现 | 单向淡入淡出字节流无回弹、6 状态 Hex/动效一致、读不改值、无假响应 |
| **G05** | 视频解码与黑屏检测 | 已实现 | FFprobe 规格核对 + FFmpeg 全片解码 + 黑屏 `< 0.20s` + MP4 (H.264) |
| **G06** | 综合评分与哈希绑定 | 已实现 | 七项权重人工评分 + 证据 + MP4/SRT SHA-256 绑定 |
| **G07** | 设备素材高清重绘 | 部分完成（26/47 `hd_1024`） | 26 张核心设备已达 `1024×1024` 透明底 PNG、12 款立绘已统一 `640×880` 透明底；**全库 2048×2048 原生 4K 重绘尚未完成**，严禁冒充原生 4K |
| **G08–G11** | 原生 4K 画布、全帧视觉、逐词对齐、全系列重制 | G08 已有原生视频回归，其余以实际证据为准 | 逐帧自动检查补充人工视觉复核；逐词对齐与全系列交付需要独立证据 |

## 3. 七项加权评分

`technical_accuracy`（25%）+ `cover_brand`（10%）+ `body_visual`（20%）+ `animation`（15%）+ `subtitle`（10%）+ `video_encoding`（10%）+ `audio`（10%）。

## 4. 仓库检查与成片复核命令

```sh
# 仓库结构与素材审计（仓库根目录，Python 3.11）
python scripts/validate_skills.py
python scripts/restore_archives.py
python -m runtime.asset_store
python scripts/audit_assets.py
python -m unittest discover -s tests -v

# 草稿自动复核
python -m runtime.cli inspect build/episode

# 成片签名证据验收
python -m runtime.cli review build/episode --packet review-packet.json --signature review-packet.sig --reviewer-key /trusted/reviewer-public.pem --evidence-dir evidence
```

`review` 是唯一成片签名验收命令。证据齐全时返回 `review_packet_complete`，存在阻塞时返回 `blocked` 并以非零状态退出。发布由操作者基于真实证据另行批准。[证据包格式与签名](../runtime/README.md#发布证据包)
