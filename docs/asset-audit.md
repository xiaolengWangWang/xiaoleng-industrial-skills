# 素材管理与溯源

## 现行素材索引

| 要做的事 | 工程入口 |
| --- | --- |
| 按设备 ID 选图 | [设备注册表](../xiaoleng-industrial-assets/assets/devices_registry.csv) |
| 按人物 ID 选立绘 | [人物注册表](../xiaoleng-industrial-assets/assets/characters_registry.csv) |
| 查询来源、正式路径和 SHA-256 | [原路径对照](../xiaoleng-industrial-assets/assets/asset_provenance.csv) |
| 校验目录、登记记录和文件 | [素材审计](../scripts/audit_assets.py) |

生产选图以设备 `availability_status=available` 或有效的人物记录为准。待复核历史素材位于 `quarantine/`，工程入口按正式路径解析。设备图为示意，厂商认证需以实际来源为准。

V10.5.2 正式目录有 47 个设备 ID、12 张 `640×880` 透明立绘、1 张背景，以及 4 个历史待复核文件。设备图中 26 张是 `1024×1024` 透明 PNG，其余 21 张按 `legacy` 分级。注册表的 `alias_of` 显式标记 3 个与主 ID 共用相同字节的兼容设备 ID。

待复核区旧名 `filter.png` 和 `gateway.png` 的图片内容分别保存在正式库的温度计和热量表文件中。[温度计](https://github.com/xiaolengWangWang/xiaoleng-industrial-assets/blob/05232144e6f402274b6537ee74ac3306dee14ff9/blobs/61db76f26caf5faba8eadf16035b86628ee3d29a9829242fd32e41699dfc8e74) · [热量表](https://github.com/xiaolengWangWang/xiaoleng-industrial-assets/blob/05232144e6f402274b6537ee74ac3306dee14ff9/blobs/c91985a57b681b0ae7ddaa573d66d6caa58c67e9247a80fc147c3cb74d019fa5)

## 变更与复核

新增或替换素材时，同步审核注册表和来源清单。运行 `python -m runtime.asset_store` 下载素材后，再执行素材审计，检查尺寸、真实格式、透明通道、SHA-256、别名和路径覆盖。正式图片的来源可追溯到 V10.5.2 原始归档。旧索引及其文件保存在此前的 Git 提交中。[V10.5.2 原始归档](../imports/v10.5.2/README.md) · [仓库检查](verification.md)

现行素材索引和 V10.3.5 归档中的 68 张原图来自不同版本的素材集合。历史回归使用归档自带的索引与原图。[V10.3.5 归档](../imports/v10.3.5/README.md)

## 素材优化包

v1.1.0 与 v1.2.0 按版本归档，包含原始说明、52 条素材质检记录及各版交付图片。可按版本查看图片并核对 SHA-256。[优化包归档](../imports/asset-optimization/README.md)
