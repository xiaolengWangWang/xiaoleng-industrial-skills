---
name: xiaoleng-industrial-assets
description: 小冷工业技术设备与品牌素材选型（V10.4.0 / Engine V10.0.4）。用于按工业场景匹配 40 类×6 状态 2.5D 设备资产 ID、20 款小冷人物立绘 ID、色彩与视觉规范，并内嵌已上传的原版背景、立绘与 2.5D 设备素材。
---
# 小冷 · 设备与品牌素材选型 V10.4.0

本 Skill 已内置当前上传的原始素材（共 1 张工业背景、8 张原版小冷立绘、43 张原版 2.5D 设备图，存放于 `assets/` 及 `assets/devices/`），其余未上传的立绘/设备仍可从 Google Drive《小冷工业技术-V10.3.4-素材与完整包》或 V10.3.5 本地包补齐。

## 1. 已内置素材清单

- **背景底图**：`assets/cover_bg_industrial_16x9.jpg`
- **原版小冷立绘（8 款）**：`assets/mascot_01.jpg`, `assets/mascot_02.jpg`, `assets/mascot_03.png`, `assets/mascot_04.jpg`, `assets/mascot_05.png`, `assets/mascot_06.jpg`, `assets/mascot_07.png`, `assets/mascot_08.jpg`（`.jpg` 格式立绘渲染时采用边缘 Flood-Fill 去除外部纯黑背景以保留黑色轮廓）
- **原版 2.5D 设备图（43 款）**：存放于 `assets/devices/`（详见 `assets/devices_registry.csv`）

## 2. 视觉基调与选型红线

- **画面风格**：深蓝工业科技背景（`assets/cover_bg_industrial_16x9.jpg`）、青金高对比配色、真实轮廓 2.5D 工业设备、无杂乱装饰元素。
- **严格实名选型**：只从 `assets/devices_registry.csv` 中选择真实存在的 `device_id`；严禁用近似设备图片冒充未入库设备，缺失时明确标注“待新增素材”。
- **模式隔离**：
  - **频道模式**：按场景选用 `mascot_01`–`mascot_20`（详见 `assets/mascot_index.md`），禁用“小课堂”“实战分享”等字样。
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
