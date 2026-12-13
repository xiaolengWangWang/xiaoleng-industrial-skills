# 素材管理与溯源

## 现行素材索引

| 要做的事 | 工程入口 |
| --- | --- |
| 按设备 ID 选图 | [设备注册表](../xiaoleng-industrial-assets/assets/devices_registry.csv) |
| 按人物 ID 选立绘 | [人物注册表](../xiaoleng-industrial-assets/assets/characters_registry.csv) |
| 查询来源、正式路径和 SHA-256 | [原路径对照](../xiaoleng-industrial-assets/assets/asset_provenance.csv) |
| 校验目录、登记记录和文件 | [素材审计](../scripts/audit_assets.py) |

生产选图以设备 `availability_status=available` 或有效的人物记录为准。待复核历史素材位于 `quarantine/`，工程入口按正式路径解析。设备图为示意，厂商认证需以实际来源为准。

当前目录含 65 个设备 ID、12 张透明立绘、4 张背景和 4 个待复核文件。设备图均为 `1024×1024` 透明 PNG。注册表的 `alias_of` 显式标记 3 个与主 ID 共用相同字节的兼容设备 ID。

待复核区旧名 `filter.png` 和 `gateway.png` 的图片内容分别保存在旧版素材库的温度计和热量表文件中。[温度计](https://github.com/xiaolengWangWang/xiaoleng-industrial-assets/blob/5d45e300a99707ab38bfe2e0cf7652cc3f84dc73/assets/devices/thermometer.png) · [热量表](https://github.com/xiaolengWangWang/xiaoleng-industrial-assets/blob/5d45e300a99707ab38bfe2e0cf7652cc3f84dc73/assets/devices/heat_meter.png)

## 变更与复核

新增或替换素材时，同步审核注册表和来源清单。运行 `python -m runtime.asset_store` 下载素材后，再执行素材审计，检查尺寸、真实格式、透明通道、SHA-256、别名和路径覆盖。正式图片来自 V10.5.2 原始归档和 v1.3.0 素材包，具体来源见原路径对照表。旧索引及其文件保存在此前的 Git 提交中。[V10.5.2 原始归档](https://github.com/xiaolengWangWang/xiaoleng-industrial-skills/blob/v1.1.1/imports/v10.5.2/README.md) · [仓库检查](verification.md)

现行素材索引和 V10.3.5 归档中的 68 张原图来自不同版本的素材集合。历史回归使用归档自带的索引与原图。[V10.3.5 归档](../imports/v10.3.5/README.md)

## 素材优化包

v1.1.0 与 v1.2.0 按版本归档，包含原始说明、52 条素材质检记录及各版交付图片。可按版本查看图片并核对 SHA-256。[优化包归档](../imports/asset-optimization/README.md)
