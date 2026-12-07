---
name: xiaoleng-industrial-assets
description: 小冷工业技术设备与品牌素材选型与渲染参数规范（V10.5.2 / Engine V10.0.4）。用于工业协议短视频分镜选图、4K 知识海报与 SVG 原理图配图、Modbus/MQTT/Kafka/OPC UA/S7 拓扑设备映射、小冷 12 款统一画布透明底立绘选型、企业交付去品牌化过滤，以及输出供渲染脚本直接消费的 JSON 资产清单与 6 状态 Hex/动效参数。内置 47/47 完整设备图（含 26 张 1024×1024 高清 2.5D 透明底 PNG）、12 款 640×880 透明底立绘与新版 1376×768 深蓝工业背景。
---
# 小冷 · 设备与品牌素材选型与工程参数规范 V10.5.2

负责按工业协议、业务场景、设备角色、画面状态与交付模式完成精准素材选型，并输出**可直接供下游 `render` / `poster` / Python 渲染引擎消费的结构化配置**（对应 Engine V10.0.4）。

---

## 1. 内置资产清单与技术规格（V10.5.2）

### 1.1 主背景规范
- **文件路径**：`assets/backgrounds/cover_bg_industrial_16x9.jpg`
- **技术参数**：`1376×768`（16:9 比例），深蓝工业网格科技背景（深邃午夜蓝渐变 + 青色等距细网格 + 边缘暖金柔光，中心区域无杂乱装饰）。
- **1080p 渲染安全区（缩放至 `1920×1080` 基准）**：
  - 标题与顶部条：`y: 28..105`
  - 核心设备/报文主舞台：`x: 80..1840, y: 115..855`
  - 底部双行字幕与立绘区：`y: 867..1062`（与主舞台保持 `>= 12px` 呼吸间距）

### 1.2 设备资产分级（47 / 47 全部 `available`）
所有设备均登记在 `assets/devices_registry.csv`（含 `device_id`、`display_name`、`category`、`file_path`、`availability_status`、`resolution_tier`、`notes`）：

- **高清 2.5D 透明底 PNG（`resolution_tier: hd_1024`，26 张，`1024×1024` RGBA，无白边/镂空已净）**：
  - **自动化与控制（9）**：`plc`、`hmi`、`vfd`、`dtu`、`gateway`、`switch`、`remote_io`、`servo`、`ipc`
  - **供热与流体机械（4）**：`boiler`、`heat_exchanger`、`circ_pump`、`electric_valve`
  - **现场仪表与传感器（5）**：`energy_meter`、`flow_meter`、`pressure_gauge`、`pressure_transmitter`、`vibration_sensor`
  - **软件与平台节点（8）**：`scada`、`mqtt_broker`、`kafka`、`telegraf`、`nodered`、`tsdb`、`rdbms`、`server`
- **旧版保留透明底 PNG（`resolution_tier: legacy`，21 张，短边 `188–438px`）**：
  - `cabinet`、`makeup_pump`、`butterfly_valve`、`ball_valve`、`motor`、`filter`、`pipe_network`、`thermometer`、`heat_meter`、`temp_sensor`、`level_meter`、`diff_pressure`、`monitor`、`mobile_app`，`meter`，以及兼容 ID `bridge`、`cloud`、`db`、`mobile`、`pc`、`sensor`。其中 `mobile`、`pc` 和 `sensor` 的原文件与主 ID 图片相同，通过注册表 `alias_of` 标记，避免同屏重复使用。

### 1.3 人物立绘规范（12 款统一透明底 PNG，零黑底依赖）
全部登记在 `assets/characters_registry.csv` 与 `assets/mascot_index.md`：
- **统一技术参数**：`640×880` RGBA PNG，脚底基线严格对齐 `bottom_pad = 24px`，顶部预留 `top_pad = 76px`，渲染时直接 Alpha 叠加即可，**无需再执行旧版 `.jpg` 边缘 Flood-Fill 去黑底**。
- **1080p 渲染精确落位**：右下角缩放高度 `h <= 195px`（等比宽度 `<= 142px`），定位 `bottom_y = 1062`、`right_x = 1880`，确保帽顶/发梢 `top_y >= 867`（距上方卡片底边 `y2 <= 855` 留足 `>= 12px` 间距，零压边、零遮挡字幕）。

| `mascot_id` | 文件路径 | 风格系列 | 动作与表情 | 推荐镜头与口播场景 |
| :--- | :--- | :--- | :--- | :--- |
| `mascot_01` | `assets/characters/mascot_01.png` | 现场工程师 | 手持万用表微笑打招呼 | 开场引入、现场仪表检测 |
| `mascot_02` | `assets/characters/mascot_02.png` | 现场工程师 | 擦汗持扳手困惑 | 痛点抛出、现场通信异常疑问 |
| `mascot_03` | `assets/characters/mascot_03.png` | 科技极客 | 双手托笔记本调试 | 协议配置、软件实操演示 |
| `mascot_04` | `assets/characters/mascot_04.png` | 科技极客 | 大笑竖大拇指 | 方案肯定、推荐最佳实践 |
| `mascot_05` | `assets/characters/mascot_05.png` | 青发讲师 | 工装持平板巡检 | 点表核对、系统参数巡检 |
| `mascot_06` | `assets/characters/mascot_06.png` | 青发讲师 | 戴眼镜单指提醒 | 核心知识点、协议硬规则强调 |
| `mascot_07` | `assets/characters/mascot_07.png` | 青发讲师 | 端咖啡夹文件夹 | 轻松科普、案例复盘过渡 |
| `mascot_08` | `assets/characters/mascot_08.png` | 青发讲师 | 西装持教鞭讲解 | 架构总览、正式课程收尾 |
| `mascot_09` | `assets/characters/mascot_09.png` | 现场工程师 | 左上指图 + 持平板 | 协议帧结构、原理图指向讲解 |
| `mascot_10` | `assets/characters/mascot_10.png` | 现场工程师 | 举琥珀警告三角牌 + 扳手 | 故障排查、踩坑避雷警告 |
| `mascot_11` | `assets/characters/mascot_11.png` | 青发讲师 | 点赞 + 青色对勾徽章 | 联调通电成功、验收通过总结 |
| `mascot_12` | `assets/characters/mascot_12.png` | 青发讲师 | 戴眼镜持放大镜托腮思考 | 抓包分析、字节级排错推理 |

---

## 2. 高频工业场景标准设备映射（选型优先用 `hd_1024`）

- **Modbus RTU / RS485 采集链路**：`energy_meter`（或 `pressure_transmitter`） → `gateway`（或 `ipc`） → `scada`
- **Modbus TCP / S7 / OPC UA 产线控制**：`plc` + `remote_io` + `vfd` + `servo` + `hmi` → `switch` → `ipc` / `scada`
- **工业 IoT 数据中台（viSCADA / EMQX 架构）**：`plc` / `gateway` → `mqtt_broker` → `telegraf` → `kafka` → `tsdb` + `rdbms` → `scada` / `monitor`
- **智慧供热 / 换热站工艺链路**：`boiler` → `heat_exchanger` → `circ_pump` + `electric_valve` + `flow_meter` + `pressure_gauge` + `pressure_transmitter` + `vibration_sensor`

---

## 3. 六种运行状态渲染参数规范（直接供代码消费）

渲染脚本绘制设备卡片边框、状态灯、连线数据脉冲或滤镜时，统一使用以下精确色值与动效参数：

| `state` | 语义 | 主色 Hex | 辅色 / 发光 Hex | 边框 / 指示灯样式 | 动效 / 滤镜参数 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `idle` | 待机 / 就绪 | `#64748B` | `#38BDF8`（35% 透明） | 1.5px 实线边框 + 常亮微弱青蓝指示点 | 无脉冲流，原图 100% 饱和度 |
| `running` | 正常运行 | `#10B981` | `#22D3EE` | 2px 实线边框 + 绿色常亮灯 | 机械/流体箭头匀速流动（`1.0x` 速度） |
| `comm` | 通信交互中 | `#06B6D4` | `#F59E0B`（青金脉冲） | 2px 青色高亮框 + 双向/单向字节流 | 30fps 丝滑脉冲粒子沿路径移动（`1.5 Hz`） |
| `alarm` | 越限告警 | `#F59E0B` | `#FEF3C7` | 2.5px 琥珀黄闪烁框 + 右上角告警三角标 | 呼吸闪烁 `1.2 Hz`（透明度 `0.45–1.0`） |
| `fault` | 硬件 / 通信故障 | `#EF4444` | `#FCA5A5` | 3px 警示红实框 + 断线红叉标记 | 快闪 `2.0 Hz`，连线改为红色虚线（`dash: 8,6`） |
| `offline` | 离线 / 失联 | `#475569` | `#334155` | 1.5px 灰色虚线框（`dash: 6,6`） | 设备图降饱和度（`saturation: 0.15`，`opacity: 0.65`） |

---

## 4. 选型红线与质量门禁约束

1. **模式强隔离**：
   - `mode: "channel"`（抖音/小冷个人 IP）：允许选用 `mascot_01`–`mascot_12`，禁用“小课堂”“实战分享”等字样。
   - `mode: "enterprise"`（企业交付/官方操作视频）：**强制 `mascot: null`**，严禁出现任何 `mascot_*` 立绘及小冷个人品牌角标，仅使用工业设备与深蓝中性背景。
2. **严禁冒充与降级透明**：只允许选用 `availability_status == "available"` 的记录；若某镜头用到 `legacy` 旧版图（短边 `< 512px`），在输出 JSON 的 `resolution_audit` 中显式标记 `needs_upscale_caution: true`，缩放渲染时不得超过原图 1.5× 以防发虚。
3. **分辨率诚实声明（对应 G07）**：当前 26 张 `hd_1024` 设备图为 `1024×1024` 高清透明 PNG、背景为 `1376×768`，其余 21 张设备保留原像素；任何对外文档或验收报告均不得宣称已完成全库 `2048×2048` 原生 4K 重绘。
4. **资产变更校验**：新增或替换文件时，扩展名必须与真实图像编码一致，设备/立绘必须为 RGBA 透明 PNG，提交前同步更新 `devices_registry.csv` / `characters_registry.csv` 并运行 `python scripts/audit_assets.py`。

---

## 5. 标准选型输出格式（供 Render / Poster 直接解析）

每次完成素材选型时，统一输出如下 JSON 结构（企业模式将 `mascot` 置为 `null`）：

```json
{
  "mode": "channel",
  "canvas": { "width": 1920, "height": 1080, "fps": 30 },
  "background": {
    "local_path": "assets/backgrounds/cover_bg_industrial_16x9.jpg",
    "resolution": "1376x768"
  },
  "mascot": {
    "mascot_id": "mascot_09",
    "local_path": "assets/characters/mascot_09.png",
    "canvas_size": "640x880",
    "placement": { "max_height_px": 195, "bottom_y": 1062, "right_x": 1880 }
  },
  "nodes": [
    {
      "asset_id": "energy_meter",
      "display_name": "三相智能电表",
      "category": "仪表",
      "availability_status": "available",
      "resolution_tier": "hd_1024",
      "state": "comm",
      "state_color": "#06B6D4",
      "local_path": "assets/devices/energy_meter.png"
    },
    {
      "asset_id": "gateway",
      "display_name": "边缘网关",
      "category": "自动化",
      "availability_status": "available",
      "resolution_tier": "hd_1024",
      "state": "running",
      "state_color": "#10B981",
      "local_path": "assets/devices/gateway.png"
    }
  ],
  "resolution_audit": {
    "hd_1024_count": 2,
    "legacy_count": 0,
    "needs_upscale_caution": false
  }
}
```

## 候选运行层交接（开发中）

不改变本 Skill 声明的历史 Engine 版本。新运行层采用 `schema_version: "1.0"` 的机器可校验契约；从仓库根目录运行 `python -m runtime.cli validate assets input.json`。总控四对象示例与交付边界见 [候选运行层指南](../docs/engine-boundary.md)。仅通过契约检查不等于技术事实或正式成片验收。
