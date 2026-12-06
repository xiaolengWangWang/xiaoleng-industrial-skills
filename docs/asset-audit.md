# 素材整理核对

从原始 52 个图片路径归并为 46 个唯一文件：31 个设备/软件示意、8 个人物、1 张背景、6 个待复核。47 个设备 ID 均保留，其中 16 个未确认可用图片。

- [设备注册表](../xiaoleng-industrial-assets/assets/devices_registry.csv) 与 [人物注册表](../xiaoleng-industrial-assets/assets/characters_registry.csv) 是选型依据。
- [原路径对照](../xiaoleng-industrial-assets/assets/asset_provenance.csv) 保留全部 52 条原始路径及 SHA-256。相同图片只存一份，不改变像素；文件扩展名遵从实际编码。
- [设备质量清单](../xiaoleng-industrial-assets/assets/asset_quality.csv) 与 [人物质量清单](../xiaoleng-industrial-assets/assets/character_quality.csv) 记录尺寸、语义复核和重绘优先级。
- [素材质量整治计划](asset-quality-plan.md) 定义目标规格、分批实施和验收门槛。
- 生产只允许调用状态为 `available` 的设备索引或有效人物索引；`quarantine` 不可用于生产。
- 当前图像保留原像素；质量清单不是重绘完成证明。
