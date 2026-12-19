# 工业协议与组件校验参考手册（V10.6.3）

## 1. Modbus FC03 请求/响应配对验算规则
- **请求帧（RTU，8 字节）**：`[SlaveID 1B] [0x03] [StartAddr Hi/Lo 2B] [Quantity Hi/Lo 2B] [CRC Lo/Hi 2B]`
- **正常响应帧（RTU）**：`[SlaveID 1B] [0x03] [ByteCount = Quantity × 2] [Reg0 Hi/Lo ... RegN-1 Hi/Lo] [CRC Lo/Hi 2B]`
- **验算步骤**：
  1. 核对响应 `SlaveID` 与请求一致（且在 `1–247` 内）。
  2. 核对 `ByteCount == 2 × Quantity`，且后续数据字节长度严格等于 `ByteCount`。
  3. 按大端序拆分每个 16 位无符号寄存器（`0–65535`）或标注有符号/浮点字节序（如 ABCD / CDAB）与工程倍率前提。
  4. 异常响应功能码为 `0x83`（`0x03 | 0x80`）+ 1 字节异常码（如 `0x02` 非法数据地址），不得伪造正常数据。

## 2. Modbus TCP MBAP 长度速查
- 读取 2 个保持寄存器请求：PDU = `03 00 00 00 02`（5 字节），`Length = 1 (Unit ID) + 5 = 0x0006`。
- 返回 2 个保持寄存器响应：PDU = `03 04 XX XX YY YY`（6 字节），`Length = 1 (Unit ID) + 6 = 0x0007`。

## 3. Kafka 分区与保留策略速查
- **有序性边界**：分区内 Offset 严格单调递增；若需同一设备时序有序，应将稳定 `device_id` 作为 Key，并明确扩分区风险。
- **容量估算**：总磁盘上限 ≈ `retention.bytes × 分区数 × 副本因子`（叠加段滚动与压缩开销），避免误将 `retention.bytes` 当成 Topic 总上限。

## 4. Telegraf / EMQX / S7 / OPC UA 核验要点
- **Telegraf（如 v1.33.0）**：核对插件全名（如 `[[inputs.modbus]]`、`[[inputs.sql]]`、`[[inputs.mqtt_consumer]]`、`[[outputs.kafka]]`）、TOML 语法、`byte_order`、`data_type` 与 `scale` 参数；不臆造不存在的配置键。
- **EMQX**：核对主题过滤语法、QoS 0/1/2 语义差异、共享订阅 `$share/<group>/<topic>` 语法及规则引擎 SQL 字段名。
- **S7（s7comm）**：核对机架/槽号（如 S7-1200/1500 常见 `0/1`，S7-300 常见 `0/2`）、DB 块非优化访问前提及字节序（大端）。
- **OPC UA**：核对 `NodeId` 命名空间与标识类型（`ns=2;s=...` / `ns=2;i=...`）、安全策略与订阅/采样周期区分。

## 5. PROFINET IO 与 EtherCAT 核验要点（需人工对照官方规范复核）
- **PROFINET IO（IEC 61158-5-10 / IEC 61158-6-10 / IEC 61784-2）**：
  - 明确区分三大角色：`IO Controller`（控制器）、`IO Device`（从站设备）与 `IO Supervisor`（组态/诊断站）；离线组态依赖 `GSDML` XML 文件且需核对设备型号与版本匹配。
  - 实时周期数据（RT）与设备发现/改名（`DCP`）直接封装在以太网二层（`EtherType 0x8892`，含 16 位 Frame ID），**不可跨三层路由器转发**；周期 RT 帧默认标记 IEEE 802.1Q VLAN 优先级 `6`（`PCP = 6`）。
  - 非周期 AR 建链与记录读写走 `UDP 34964`（可路由，但不能替代同网段二层周期 RT）；`LLDP`（`IEEE 802.1AB`）仅限相邻端口邻接发现，交换机**不得跨端口透传转发**。
  - 明确区分常规 `RT` 与等时同步实时 `IRT`（运动控制周期最低可达 `31.25 µs`，需专用硬件调度交换机），逻辑示意图中不混为一谈。
- **EtherCAT（IEC 61158 / ETG 官方规范）**：
  - 帧封装使用 `EtherType 0x88A4`；从站描述文件为 `ESI` XML（区别于 PROFINET 的 `GSDML`）。
  - 核对过程数据 `PDO`（周期实时）与服务数据 `SDO`（非周期参数读写）语义边界；通过工作计数器 `WKC`（Working Counter）校验从站实际读写完成次数。
