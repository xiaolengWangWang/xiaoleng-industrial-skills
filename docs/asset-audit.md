# 素材整理核对

从原始 52 个图片路径归并为 46 个唯一文件：31 个设备/软件示意、8 个人物、1 张背景、6 个待复核。47 个设备 ID 均保留，其中 16 个未确认可用图片。无法确认的素材不做替代。

- 列表见 [设备注册表](../xiaoleng-industrial-assets/assets/devices_registry.csv) 和 [人物注册表](../xiaoleng-industrial-assets/assets/characters_registry.csv)。
- [原路径对照](../xiaoleng-industrial-assets/assets/asset_provenance.csv) 保留全部 52 条原始路径及 SHA-256。完全相同的图片复用一个存储文件，不改变像素。图片扩展名遵从实际编码。
- 生产只允许调用状态为 `available` 的设备索引或有效人物索引；`quarantine` 不可用于生产。设备图为示意，不是厂商认证。
- 人物 04、05、08 保留已正确的原编号；其余入库编号为此次整理的本地编号，不代表旧包约定的姿态。
