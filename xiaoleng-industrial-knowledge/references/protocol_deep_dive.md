# 小冷工业技术协议与架构深度速查（V10.4.0）

## 1. Modbus 协议族边界与排障速查
- **Modbus RTU**：RS485/RS232 串口，`[站号 1B][功能码 1B][数据][CRC16 2B（低字节在前）]`，依赖 3.5 字符静默间隔分帧；仅支持一主多从顺序轮询（单播站号 `1–247`，广播 `0` 仅写不读且无响应）。
- **Modbus RTU over TCP**：TCP 透传字节流，**无 MBAP 头、保留末尾 2B CRC16**（常见于 4G DTU 或普通串口服务器透传模式）；多主并发仍会导致底层 RS485 总线碰撞。
- **Modbus TCP**：以太网默认端口 `502`，**7 字节 MBAP 头**（Transaction ID 2B + Protocol ID `00 00` 2B + Length 2B + Unit ID 1B）+ PDU，**去掉 CRC16**；`Length = 1 (Unit ID) + PDU 字节数`；支持多主站基于 Transaction ID 并发请求。
- **地址偏移与批量读**：PLC 习惯 1 基前缀（`0xxxx`/`1xxxx`/`3xxxx`/`4xxxx`）对应协议 0 基偏移（`0x0000` 起）；单次读保持/输入寄存器上限 **125 个**，遇到保留空洞地址必须拆包防报 `0x02` 非法数据地址异常。
- **数据类型与拆位**：32 位浮点注意 `ABCD` 与 `CDAB` 字节序；负值（如冷库温度、功率因数）必须按有符号 `INT16` 解析（无符号值 `> 32767` 时减 `65536`）；状态字按 `(Val >> N) & 1` 从 `B0`（低位）到 `B15`（高位）拆位。

## 2. MQTT（v3.1.1 / v5.0）与 EMQX 速查
- **架构**：基于 TCP 长连接（默认 `1883` / TLS `8883`）的发布/订阅模型，固定报头最小 2 字节，依靠 `Keep Alive` 心跳维持会话。
- **通配符红线**：`+` 匹配单层级，`#` 匹配零或多层级且**必须位于过滤器末尾**；通配符仅允许用于订阅（Subscribe），严禁用于发布（Publish）。
- **EMQX 工程要点**：区分 QoS 0/1/2 语义；多消费者实例消费同一设备主题时使用共享订阅 `$share/<group>/<topic>` 避免重复消费。

## 3. Apache Kafka 与 Telegraf（v1.33.0）速查
- **Kafka 保序与容量**：仅保证**单分区内** Offset 严格有序；同设备时序保序需以稳定 `device_id` 作为 Key，且扩分区会破坏既有 Key 映射；`retention.bytes` 按单分区计算（总磁盘上限约 `retention.bytes × 分区数 × 副本因子`）。
- **Telegraf（v1.33.0）**：核对插件全名（`[[inputs.modbus]]`、`[[inputs.sql]]`、`[[inputs.mqtt_consumer]]`、`[[outputs.kafka]]`），重点检查字节序（`byte_order`）、缩放倍率（`scale`）与连接池超时配置，不编造不存在的配置键。
