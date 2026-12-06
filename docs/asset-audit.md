# 素材管理与溯源

## 现行素材索引

| 要做的事 | 工程入口 |
| --- | --- |
| 按设备 ID 选图 | [设备注册表](../xiaoleng-industrial-assets/assets/devices_registry.csv) |
| 按人物 ID 选立绘 | [人物注册表](../xiaoleng-industrial-assets/assets/characters_registry.csv) |
| 查询原路径、归并结果和 SHA-256 | [原路径对照](../xiaoleng-industrial-assets/assets/asset_provenance.csv) |
| 校验目录、登记记录和文件 | [素材审计](../scripts/audit_assets.py) |

生产选图应使用状态为 `available` 的设备记录或有效的人物记录。待复核素材位于 `quarantine/`，缺图时保留未确认状态。设备图为示意，厂商认证需以实际来源为准。

现行整理从 52 个原始图片路径归并为 46 个唯一文件，包含 31 个设备或软件示意、8 个人物、1 张背景和 6 个待复核项。47 个设备 ID 中有 16 个未确认可用图片。人物 04、05、08 保留已确认的原编号，其余入库编号为本地整理编号。

## 变更与复核

新增或替换素材时，同步审核对应注册表及原路径对照。完全相同的图片复用一个文件，文件扩展名与实际编码一致。提交前运行素材审计，检查文件格式、尺寸、SHA-256 和索引覆盖。[仓库检查](verification.md)

现行素材索引和 V10.3.5 归档中的 68 张原图来自不同版本的素材集合。历史回归使用归档自带的索引与原图。[V10.3.5 归档](../imports/v10.3.5/README.md)

## 素材优化包

v1.1.0 与 v1.2.0 按版本归档，包含原始说明、52 条素材质检记录及各版交付图片。可按版本查看图片并核对 SHA-256。[优化包归档](../imports/asset-optimization/README.md)
