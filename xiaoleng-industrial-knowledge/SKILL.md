---
name: xiaoleng-industrial-knowledge
description: 小冷工业技术知识建模与协议校验（V10.6.3 / Engine V11.0.3）。用于生成结构化知识对象、技术口播稿及工业协议硬性校验（Modbus RTU/TCP、MQTT、Kafka、OPC UA、S7、EMQX、Telegraf、Node-RED、Profinet、EtherCAT）。
---
# 小冷 · 工业知识与协议校验 V10.6.3

负责技术源头把关：**先完成协议与事实核验，再输出统一 `KnowledgeObject` 与口播文案**。未通过技术校验的内容不得进入分镜或海报制作。

## 1. 标准输出结构（`KnowledgeObject`）

所有知识任务均输出以下字段，供下游分镜、字幕、海报模块直接复用：
- **slug**：英文短标识（如 `modbus_fc03_read`、`kafka_partition_routing`）
- **title / subtitle**：主标题（**`≤ 60` 字符**，避免 `validate job` / `export_svg` 拒收）与一句说清机制的副标题
- **version**：明确协议标准或软件版本（如 `Modbus Application Protocol V1.1b3`、`Telegraf v1.33.0`）
- **scope**：适用前提与边界（**`≤ 85` 字符**，`validate_handoff` 阶段前置拦截超长文本，如串口主从半双工、单播站号范围、倍率换算条件）
- **points**：按「单个知识点 → 核心机制 → 验算示例 → 工程易错点 → 一句话总结」展开；**勿手写 `1.`、`2、`、`（3）` 等前导序号**（海报渲染器自动编号）
- **references**：官方标准或文档依据（未核实项必须标明“待核实”，禁止编造出处）

课程规划按 **基础原理 → 部署接入 → 运维排障 → 工程实战** 四阶递进。

## 2. 工业协议硬性校验清单（G01 核心规则）

详细校验细则见 `references/protocol_checklist.md`，以下为必须逐项核对的红线：

- **Modbus 四大数据区（逻辑模型）**：
  - `0x` 线圈（Coils）：1 bit，读写（FC01 读 / FC05 单写 / FC15 多写）
  - `1x` 离散输入（Discrete Inputs）：1 bit，只读（FC02 读）
  - `3x` 输入寄存器（Input Registers）：16 bit，只读（FC04 读）
  - `4x` 保持寄存器（Holding Registers）：16 bit，读写（FC03 读 / FC06 单写 / FC16 多写）
  - 读操作只反映外部状态变化后的读取结果，严禁暗示读命令会改变设备值。
- **Modbus RTU & RS485**：
  - 核对 CRC-16（低字节在前、高字节在后）；展示字节数与实际报文逐字节一致。
  - 单播站号 `1–247`；站号 `0` 为广播，**广播写入无响应，不得据此判定执行成功**，也不得进入单播轮询。
  - 状态字 `0–65535`，位序标注 `B15`（左/高位）到 `B0`（右/低位）；温度/压力等倍率换算必须注明厂商前提（如 `raw / 10`）。
  - RS485 终端电阻（典型 120Ω）跨接在总线物理两端，设备并联挂接（菊花链），严禁画成串联。
- **Modbus TCP**：
  - MBAP 头固定 7 字节（Transaction ID 2B + Protocol ID 2B + Length 2B + Unit ID 1B）。
  - `Length` 字段 = `Unit ID (1B)` + `PDU` 长度，**不含前 6 字节**。
- **MQTT（v3.1.1 / v5.0）**：
  - `+` 仅匹配单层级；`#` 匹配零或多层级且**必须位于主题过滤器末尾**。
  - 通配符仅用于订阅过滤器，严禁用于发布（Publish）主题。
- **Kafka**：
  - 仅保证**单分区内**消息追加有序，不保证跨分区全局有序。
  - Key 路由受分区数及分区器算法影响，扩分区会改变既有 Key 的路由落点。
  - 消费者组用于并行消费与负载均衡，**不等同于消息去重**；`retention.bytes` 按单分区计算。
- **其他协议与组件（OPC UA / S7 / Telegraf / EMQX / Node-RED / Profinet / EtherCAT）**：
  - 严格按对应官方版本规范核验字段、端口、数据模型与配置键名；不覆盖自动验算的协议必须注明“需人工对照官方文档复核”。

## 3. 表达与合规约束

- 严禁绝对化性能承诺（如“零延迟”“100% 不丢包”“秒杀某品牌”）和未经证实的品牌对比。
- 严禁在公开知识或示例配置中出现内部项目名称、真实内网 IP 或敏感凭证。
- 历史 V7 资料中的绝对化表述不得直接沿用；不把原理示意称为现场抓包实测。
- 频道模式禁用“小课堂”“实战分享”等用语；企业交付模式保持中性技术文档口吻。

## 默认运行入口

运行 `python -m runtime.cli validate knowledge input.json` 校验知识对象的结构。技术数据及来源由撰稿人核实，结构检查结果随知识对象交给下游。[运行层指南](../docs/engine-boundary.md)
