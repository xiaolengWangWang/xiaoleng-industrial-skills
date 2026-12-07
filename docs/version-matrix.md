# 版本矩阵与归档

七个现行 Skill 共用 `runtime/` 默认引擎。Bundle 版号见 `BUNDLE_VERSION.txt`。Skill 版本描述模块规范，Engine 版本描述共有的本地运行层，JSON 契约保留 `schema_version: "1.0"`。机器检查读取版本矩阵 JSON。[仓库整理版号](../BUNDLE_VERSION.txt) · [版本矩阵 JSON](version-matrix.json)

## 主线模块

| 模块 | Skill | 声明的 Engine |
|---|---|---|
| xiaoleng-industrial-assets | 10.6.0 | 11.0.0 |
| xiaoleng-industrial-audio | 10.6.0 | 11.0.0 |
| xiaoleng-industrial-knowledge | 10.6.0 | 11.0.0 |
| xiaoleng-industrial-poster | 10.6.0 | 11.0.0 |
| xiaoleng-industrial-quality | 10.6.0 | 11.0.0 |
| xiaoleng-industrial-render | 10.6.0 | 11.0.0 |
| xiaoleng-industrial-video | 10.6.0 | 11.0.0 |

## 版本归档

| 版本 | 已归档范围 |
| --- | --- |
| Engine V10.4.0 引擎增量 | 16 个原始文件，含字幕术语保护、动态样式和音轨封装。[引擎归档](../imports/engine-v10.4.0/README.md) |
| Engine V10.3.0 引擎增量 | 14 个原始文件，包含 30 fps H.264 短片、4K 海报、SVG 原理图和回归测试。[引擎归档](https://github.com/xiaolengWangWang/xiaoleng-industrial-skills/blob/v1.1.1/imports/engine-v10.3.0/README.md) |
| Engine V10.2.0 引擎增量 | 11 个原始文件，包含单帧渲染、双轨 SRT 与回归测试。[引擎归档](https://github.com/xiaolengWangWang/xiaoleng-industrial-skills/blob/v1.1.1/imports/engine-v10.2.0/README.md) |
| V10.5.2 增量 / Engine V10.0.4 | 六个模块、80 个原始文件，含 60 张图片及 26 张高清设备图。[增量归档](https://github.com/xiaolengWangWang/xiaoleng-industrial-skills/blob/v1.1.1/imports/v10.5.2/README.md) |
| V10.5.1 增量 / Engine V10.0.4 | 六个更新模块、80 个原始文件，含 60 张图片。[增量归档](https://github.com/xiaolengWangWang/xiaoleng-industrial-skills/blob/v1.1.1/imports/v10.5.1/README.md) |
| V10.3.5 / Engine V10.0.4 | 七个完整模块，113 个来源文件，可还原 106 个运行文件。[完整归档](../imports/v10.3.5/README.md) |
| V10.3.4 部分导入 | 已归档海报包，来源清单保留其他模块的预期摘要。[部分归档](https://github.com/xiaolengWangWang/xiaoleng-industrial-skills/blob/v1.1.1/imports/v10.3.4/README.md) |

V10.3.4 原始总控文档随 V10.5.2 来源包归档。[原始总控](https://github.com/xiaolengWangWang/xiaoleng-industrial-skills/blob/v1.1.1/imports/v10.5.2/xiaoleng-industrial-video/references/original-skill-v10.3.4.md)

仓库结构与归档的变更见[整理记录](../CHANGELOG.md)。
