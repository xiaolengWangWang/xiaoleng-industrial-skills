---
name: xiaoleng-industrial-assets
description: 小冷工业技术设备与品牌素材选型与渲染参数规范（V10.6.3 / Engine V11.0.3）。用于工业协议短视频分镜选图、4K 知识海报与 SVG 原理图配图、Modbus/MQTT/Kafka/OPC UA/S7/Profinet/EtherCAT 拓扑与网络调试设备映射、小冷 12 款统一画布透明底立绘选型、企业交付去品牌化过滤，以及输出供渲染脚本直接消费的 JSON 资产清单与 6 状态 Hex/动效参数。已对齐素材库 v1.3.0，登记 65/65 全量 1024×1024 高清 2.5D 透明底设备图（62 个独立 PNG + 3 个兼容别名）、12 款 640×880 透明底立绘与 4 张高清工业背景（2720×1530 / 1530×2720）。
---
# 小冷 · 设备与品牌素材选型与工程参数规范 V10.6.3

负责按工业协议、业务场景、设备角色、画面状态与交付模式完成精准素材选型，并输出**可直接供下游 `render` / `poster` / Python 渲染引擎消费的结构化配置**（对应 Engine V11.0.3 / 素材库 v1.3.0）。

## 1. 现行资产清单与技术规格（素材库 v1.3.0）

### 1.1 高清背景规范（4 张 JPG，按场景匹配）
所有背景渲染到不同画幅时统一采用 **cover 居中裁切适配**，严禁非等比拉伸变形。

| 文件路径 | 像素尺寸 | 比例 | 风格说明 | 推荐用途 |
| :--- | :--- | :--- | :--- | :--- |
| `assets/backgrounds/cover_bg_industrial_16x9.jpg` | `2720×1530` | 16:9 | 深蓝工业网格 + 科技柔光焦点 | 频道模式视频封面、横版海报主视觉 |
| `assets/backgrounds/stage_bg_dark_grid_16x9.jpg` | `2720×1530` | 16:9 | 暗色低干扰工业细网格 | 视频正文主舞台、多设备拓扑与报文演示 |
| `assets/backgrounds/enterprise_bg_clean_16x9.jpg` | `2720×1530` | 16:9 | 中性洁净浅暗工业质感 | **企业交付模式默认背景**（去个人 IP 感） |
| `assets/backgrounds/poster_bg_vertical_9x16.jpg` | `1530×2720` | 9:16 | 竖向深蓝工业科技网格 | 竖版 9:16 海报、手机长图与短视频图文封面 |

- **1080p 渲染安全区（`1920×1080` 基准，1440p/4K 等比缩放）**：
  - 标题与顶部条：`y: 28..105`
  - 核心设备/报文主舞台：`x: 80..1840, y: 115..855`
  - 底部双行字幕与立绘区：`y: 867..1062`（与主舞台保持 `>= 12px` 呼吸间距）

### 1.2 设备资产分级（65 / 65 全部 `available` 且 `hd_1024`，零 `legacy`）
所有设备均登记在 `assets/devices_registry.csv`（65 行，统一沿用 4 大标准分类；溯源清单见 `assets/asset_provenance.csv`，共 85 条原始记录，含 65 设备 + 12 立绘 + 4 背景 + 4 待复核 `quarantine`）：

- **全量高清 2.5D 透明底 PNG（`resolution_tier: hd_1024`，65 条 = 62 个独立 `1024×1024` RGBA PNG + 3 个共享哈希兼容别名，无白边/镂空已净）**：
  - **自动化（23）**：`plc`、`hmi`、`vfd`、`dtu`、`gateway`、`switch`、`remote_io`、`servo`、`ipc`、`cabinet`、`bridge`、`pc`（别名 `→ monitor`）；**v1.3.0 新增（11）**：`s7_plc`（模块化 S7 风格 PLC）、`industrial_firewall`（工业防火墙/网闸）、`serial_server`（4 口工业串口服务器）、`profinet_io`（分布式总线从站 IO）、`core_switch_rack`（1U 机架式核心交换机）、`ring_switch_din`（导轨冗余环网光交换机）、`industrial_router`（工业 4G/5G 无线路由器）、`fiber_transceiver`（工业光纤收发器）、`serial_server_rack`（1U 机架式多口串口服务器）、`serial_server_din`（导轨双口 RS-485 串口服务器）、`usb_rs485_converter`（隔离型 USB 转 RS-485 调试器）
  - **供热机械（10）**：`circ_pump`、`makeup_pump`、`electric_valve`、`butterfly_valve`、`ball_valve`、`heat_exchanger`、`boiler`、`motor`、`filter`、`pipe_network`
  - **仪表（16）**：`thermometer`、`pressure_gauge`、`heat_meter`、`flow_meter`、`energy_meter`、`pressure_transmitter`、`temp_sensor`、`level_meter`、`diff_pressure`、`vibration_sensor`、`meter`、`sensor`（别名 `→ temp_sensor`）；**v1.3.0 新增（4）**：`multimeter`（工业数字万用表）、`process_calibrator`（工业过程信号校验仪）、`oscilloscope`（手持工业数字示波器）、`cable_tester`（工业网线测线仪）
  - **软件（16）**：`mqtt_broker`、`kafka`、`telegraf`、`nodered`、`tsdb`、`rdbms`、`server`、`scada`、`monitor`、`mobile_app`、`cloud`、`db`、`mobile`（别名 `→ mobile_app`）；**v1.3.0 新增（3）**：`opcua_server`（OPC UA 服务器节点）、`packet_analyzer`（工业协议抓包分析仪）、`server_rack_cabinet`（机房服务器集群整柜）
- **兼容别名约束**：`mobile`（`→ mobile_app`）、`pc`（`→ monitor`）、`sensor`（`→ temp_sensor`）通过 `alias_of` 关联并共享同一图片哈希，**严禁与主 ID 同屏重复使用**（运行时契约校验会自动拦截同屏规范 ID 冲突）。
- **细长与 1U 设备视觉体量补偿**：`temp_sensor`（不透明占比 `14.8%`）、`makeup_pump`（`16.2%`）、`serial_server_rack`（`18.4%`）、`core_switch_rack`（`19.7%`）在透明画布中占比较低，与其他方形设备并排时建议按非透明外接框裁边或额外放大 `1.25×–1.45×`。
- **轻微目检备注**：`multimeter` 底部插孔色环为已知轻微写实可调项，不影响教学与拓扑辨识。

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

## 2. 高频工业场景标准设备映射（全量 `hd_1024`）

- **Modbus RTU / RS485 采集链路**：`energy_meter`（或 `pressure_transmitter` / `temp_sensor`） → `serial_server_din`（或 `serial_server` / `gateway`） → `scada`
- **S7 / PROFINET / OPC UA 产线控制**：`s7_plc`（或 `plc`） + `profinet_io`（或 `remote_io`） + `vfd` + `servo` + `hmi` → `ring_switch_din` → `opcua_server` / `ipc` / `scada`
- **工控网络隔离与机房汇聚**：`cabinet` + `serial_server_rack` → `fiber_transceiver` → `core_switch_rack` → `industrial_firewall` → `industrial_router` / `server_rack_cabinet`
- **工业 IoT 数据中台（viSCADA / EMQX 架构）**：`plc` / `gateway` → `mqtt_broker` → `telegraf` → `kafka` → `tsdb` + `rdbms` → `scada` / `monitor` / `mobile_app`
- **智慧供热 / 换热站工艺链路**：`boiler` → `heat_exchanger` → `circ_pump` + `makeup_pump` + `electric_valve` + `butterfly_valve` + `ball_valve` + `filter` + `pipe_network` + `flow_meter` + `heat_meter` + `pressure_gauge` + `pressure_transmitter` + `diff_pressure` + `thermometer` + `level_meter` + `vibration_sensor`
- **现场通信排错与仪表调试**：`usb_rs485_converter` + `packet_analyzer` + `multimeter` + `process_calibrator` + `oscilloscope` + `cable_tester`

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

## 4. 选型红线与质量门禁约束

1. **模式强隔离**：
   - `mode: "channel"`（抖音/小冷个人 IP）：优先按镜头选用 `cover_bg_industrial_16x9.jpg`（封面）、`stage_bg_dark_grid_16x9.jpg`（舞台）或 `poster_bg_vertical_9x16.jpg`（竖版），允许选用 `mascot_01`–`mascot_12`，禁用“小课堂”“实战分享”等字样。
   - `mode: "enterprise"`（企业交付/官方操作视频）：**强制 `mascot: null`**，优先选用 `enterprise_bg_clean_16x9.jpg`，严禁出现任何 `mascot_*` 立绘及小冷个人品牌角标。
2. **可用性与降级透明**：只允许选用 `availability_status == "available"` 的记录；现行 65 条设备均为 `hd_1024`（`legacy_count: 0`）。若在自定义目录中引入 `legacy` 旧图（短边 `< 512px`），须在 `resolution_audit` 中显式标记 `needs_upscale_caution: true`，缩放不得超过原图 `1.5×`。
3. **分辨率诚实声明（对应 G07）**：当前 65 条设备记录（62 个独立 PNG + 3 个兼容别名）均为 `1024×1024` RGBA 透明 PNG（`hd_1024`）、12 款立绘为 `640×880` RGBA PNG、4 张背景为 `2720×1530`（16:9）/ `1530×2720`（9:16）JPG；**任何对外文档或验收报告均不得宣称已完成全库 `2048×2048` 原生 4K 设备重绘**；在 1440p/4K 定制画布排版时，建议调用 `runtime.custom_motion.resize_aspect_fit()`（替代 `Image.thumbnail()`）并附带 `ScaleAuditTracker` 如实记录每项缩放比。
4. **资产变更校验**：新增或替换文件时，扩展名必须与真实图像编码一致，设备/立绘必须为 RGBA 透明 PNG，提交前同步更新 `devices_registry.csv`、`asset_provenance.csv`、`characters_registry.csv` 与 `scripts/asset-manifest.json` / `scripts/asset-locations.json` 并恢复素材，再运行 `python scripts/audit_assets.py`。

## 5. 标准选型输出格式（严格对齐 `schemas/assets.schema.json`）

每次完成素材选型时，统一输出如下 JSON 结构（企业模式将 `mascot` 置为 `null` 并改用 `enterprise_bg_clean_16x9.jpg`）。若下游需走 `export_svg`，`display_name` 须同时满足单排拓扑字符上限（1–8 节点分别 `≤ 94 / 45 / 29 / 21 / 16 / 13 / 10 / 9` 字符，例如 6 节点时 `s7_plc` 简写为 `模块化 PLC（S7）`）：

```json
{
  "schema_version": "1.0",
  "mode": "channel",
  "canvas": { "width": 1920, "height": 1080, "fps": 30 },
  "background": {
    "local_path": "assets/backgrounds/stage_bg_dark_grid_16x9.jpg",
    "resolution": "2720x1530"
  },
  "mascot": {
    "mascot_id": "mascot_09",
    "local_path": "assets/characters/mascot_09.png",
    "canvas_size": "640x880",
    "placement": { "max_height_px": 195, "bottom_y": 1062, "right_x": 1880 }
  },
  "nodes": [
    {
      "asset_id": "s7_plc",
      "display_name": "模块化 PLC（S7）",
      "category": "自动化",
      "availability_status": "available",
      "resolution_tier": "hd_1024",
      "state": "comm",
      "state_color": "#06B6D4",
      "local_path": "assets/devices/s7_plc.png"
    },
    {
      "asset_id": "core_switch_rack",
      "display_name": "1U 机架式核心交换机",
      "category": "自动化",
      "availability_status": "available",
      "resolution_tier": "hd_1024",
      "state": "running",
      "state_color": "#10B981",
      "local_path": "assets/devices/core_switch_rack.png"
    }
  ],
  "resolution_audit": {
    "hd_1024_count": 2,
    "legacy_count": 0,
    "needs_upscale_caution": false
  }
}
```

## 默认运行入口

运行 `python -m runtime.cli validate assets input.json` 校验素材对象。需要查看原图时运行 `python -m runtime.asset_store --current-only`，下载器会按固定提交恢复并校验图片。[运行层指南](../docs/engine-boundary.md)
