---
name: xiaoleng-industrial-assets
description: 小冷工业技术设备与品牌素材选型（V10.4.0 / Engine V10.0.4）。用于按工业场景匹配 40 类×6 状态 2.5D 设备资产 ID、20 款小冷人物立绘 ID、色彩与视觉规范，并提供已核对的本仓库素材索引。
---
# 小冷 · 设备与品牌素材选型 V10.4.0

本仓库素材只是原始规范的一部分，以本地索引为准。

## 1. 本地素材

- 背景：`assets/backgrounds/cover_bg_industrial_16x9.jpg`。
- 人物：按 `assets/characters_registry.csv` 选择，姿态与头像编号不代表上游包的同名素材。
- 设备：按 `assets/devices_registry.csv` 选择，仅允许 `status=available`；缺失时用文字或中性占位，不用其它设备冒充。
- `assets/quarantine/` 只用于复核，禁止进入生产素材选择。原名、真实格式和 SHA-256 见 `assets/asset_provenance.csv`。

## 2. 视觉基调与选型红线

- **画面风格**：深蓝工业科技背景（`assets/backgrounds/cover_bg_industrial_16x9.jpg`）、青金高对比配色、真实轮廓 2.5D 工业设备、无杂乱装饰元素。
- **严格实名选型**：只从 `assets/devices_registry.csv` 中选择真实存在的 `device_id`；严禁用近似设备图片冒充未入库设备，缺失时明确标注“待新增素材”。
- **模式隔离**：
  - **频道模式**：按场景从本地可用人物中选用（详见 `assets/mascot_index.md`），禁用“小课堂”“实战分享”等字样。
  - **企业交付模式**：**禁止使用任何 `mascot_*` 立绘及小冷个人品牌角标**，仅选用纯工业设备与中性背景。
- **分辨率诚实说明（对应 G07）**：当前资产库保留原像素（未达 2048×2048 原生高清重绘验收），不得宣称已完成高清重绘或冒充原生 4K 素材。

## 3. 六种标准运行状态（40 类 × 6 状态）

| 状态 ID | 语义 | 典型视觉指示 |
|---|---|---|
| `idle` | 待机/就绪 | 低亮青蓝或中性灰指示灯，无脉冲流 |
| `running` | 正常运行 | 稳定绿/青亮灯，机械/流体动态指示开启 |
| `comm` | 通信交互中 | 高亮青金数据脉冲与方向箭头 |
| `alarm` | 越限告警 | 琥珀黄闪烁外框与告警角标 |
| `fault` | 硬件/通信故障 | 警示红高亮、断线/超时标记 |
| `offline` | 离线/失联 | 整体降饱和度置灰，断开标记 |

## 4. 输出格式（供 Render / Poster 复用）

选型结果统一输出：`asset_id`、`display_name`、`category`、`state`、`local_path`、`mascot_id`（企业模式填 `none`）。
