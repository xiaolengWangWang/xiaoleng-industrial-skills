# 小冷工业技能包 V10.5.2 增量归档

来源目录为 `xiaoleng-industrial-skills-v10-4`。资产模块为 V10.5.2，其他五个模块为 V10.5.0，均声明 Engine V10.0.4。

| 模块 | Skill 入口 |
| --- | --- |
| 素材与资产清单 | [assets](xiaoleng-industrial-assets/SKILL.md) |
| 字幕与配音 | [audio](xiaoleng-industrial-audio/SKILL.md) |
| 海报与原理图 | [poster](xiaoleng-industrial-poster/SKILL.md) |
| 成片质量验收 | [quality](xiaoleng-industrial-quality/SKILL.md) |
| 分镜与动画 | [render](xiaoleng-industrial-render/SKILL.md) |
| 总控与任务编排 | [video](xiaoleng-industrial-video/SKILL.md) |

归档保留 80 个原始文件。60 张图片通过格式和完整性检查，设备注册表的 47 条记录以及人物注册表的 12 条记录均有对应图片。26 张设备图为 1024×1024 透明 PNG，比 V10.5.1 多 6 张。更新的图包括 DTU、Kafka、Node-RED、服务器、Telegraf 和时序数据库。[V10.5.1 增量归档](../v10.5.1/README.md)

原同步脚本随包存档。脚本包含删除旧图和切换分支的命令，各项检查仍须单独确认结果。版本启用时按工程文档核对模块和 Engine。[工程文档](../../docs/README.md)

在本目录运行 `sha256sum -c SHA256SUMS.txt` 可复核原始文件。
