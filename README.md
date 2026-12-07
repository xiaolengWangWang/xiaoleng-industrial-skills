# 小冷工业技术 Skill

用于工业技术科普和视频制作。七个 Skill 覆盖技术核查、脚本与分镜、素材、字幕与配音、海报，以及成片质量验收。

## 从这里开始

- **导入 Skill**。在支持 GitHub 仓库导入的平台填写 `xiaolengWangWang/xiaoleng-industrial-skills`，分支选择 `main` 或「默认」。若平台让你选择 Skill 目录，从 [video 总控](xiaoleng-industrial-video/SKILL.md) 开始，再按任务选用下表模块。
- **本地运行**。用随仓的 Modbus FC03 示例验证输入并生成双轨字幕草稿。[快速开始](docs/quickstart.md#运行现行示例)
- **取用素材**。浏览设备图、人物立绘和背景，或让运行时自动获取固定版本。[素材仓库](https://github.com/xiaolengWangWang/xiaoleng-industrial-assets/tree/main/assets)
- **维护与验收**。查阅[工程文档](docs/README.md)和[验证与发布](docs/verification.md)。

## 现行模块

| 模块 | 工程职责 |
| --- | --- |
| [video](xiaoleng-industrial-video/SKILL.md) | 总控、输出模式与任务编排 |
| [knowledge](xiaoleng-industrial-knowledge/SKILL.md) | 工业协议核查、知识对象与技术依据 |
| [assets](xiaoleng-industrial-assets/SKILL.md) | 设备、人物与背景选型 |
| [render](xiaoleng-industrial-render/SKILL.md) | 分镜规格、动画模板与渲染方案 |
| [audio](xiaoleng-industrial-audio/SKILL.md) | 字幕、时间轴与配音 |
| [poster](xiaoleng-industrial-poster/SKILL.md) | 知识海报与 SVG 原理图 |
| [quality](xiaoleng-industrial-quality/SKILL.md) | 质量门禁、证据与发布评审 |

各 Skill 的声明版本以版本矩阵为准。V10.3.5 完整运行版保存在 `imports/`，较早历史快照可用 `python scripts/restore_archives.py` 还原。原图和历史 ZIP 由 [Industrial Assets](https://github.com/xiaolengWangWang/xiaoleng-industrial-assets) 提供，运行时按固定提交下载和校验。[版本矩阵与归档](docs/version-matrix.md)
