# Engine 交付边界

| 环境 | 能力和依赖 | 对应入口 |
| --- | --- | --- |
| 根目录的七个现行 Skill 与 Engine V11.0.0 | 在仓库根目录共用 `runtime/`，覆盖知识、分镜、素材、字幕、海报和签名评审 | [现行版本矩阵](version-matrix.md) |
| V10.3.5 归档运行目录 | 可还原 Engine V10.0.4 的源码、素材和测试，支持本地预览、渲染、海报与发布检查 | [V10.3.5 运行指南](quickstart.md) |
| Engine V10.4.0 独立归档 | 字幕保护和高亮、动态样式、音轨封装，保留原始素材路径和 14 项回归 | [Engine V10.4.0 归档](../imports/engine-v10.4.0/README.md) |
| Engine V10.3.0 独立归档 | 30 fps 短片编码、4K 海报、SVG 原理图及 12 项回归。使用 V10.5.2 归档素材布局复跑 | [Engine V10.3.0 归档](https://github.com/xiaolengWangWang/xiaoleng-industrial-skills/blob/v1.1.1/imports/engine-v10.3.0/README.md) |
| Engine V10.2.0 独立归档 | 单帧渲染、时间轴、双轨 SRT 和部分成片检查。归档说明提供原始测试的素材目录布局 | [Engine V10.2.0 归档](https://github.com/xiaolengWangWang/xiaoleng-industrial-skills/blob/v1.1.1/imports/engine-v10.2.0/README.md) |
| 交互式或网页导入环境 | 各 Skill 独立注册。需按平台实际支持的文件类型和工具传递素材、知识对象与证据 | [总控 Skill](../xiaoleng-industrial-video/SKILL.md) |

归档脚本 `template_series_v10.py`、`v10_poster.py` 和 `v10_release.py` 用于复跑对应的历史版本。现行 Skill 从仓库根目录使用 `python -m runtime.cli`。

V10.3.5 的 1440p 和 4K 输出来自 1080p 画布放大。该版本的原生高清画布、全帧碰撞检查、真实词级对齐、全系列重制和素材原生高清重绘仍待验证或完善。[V10.3.5 原始验收记录](../imports/v10.3.5/VALIDATION.md)

## 默认运行层

`runtime/` 使用现行素材注册表和版本化 Schema。`validate job` 校验四对象交接，`draft` 导出双轨字幕并可选生成海报和 SVG，`episode` 生成整集草稿 MP4。`inspect` 可重新验证成片文件和解码结果。首次使用默认素材目录时会按固定提交下载图片，此后可离线复用。真实配音须提供逐镜音频。用 `review` 提交签名证据包，运行层重新检查媒体、哈希和签名，再由操作者决定是否发布。[运行层说明](../runtime/README.md)

示例：

```sh
python -m runtime.cli validate job examples/modbus_fc03_draft.json
python -m runtime.cli draft examples/modbus_fc03_draft.json --out build/modbus-fc03
# 可选：加 --poster --font /path/to/NotoSansCJKsc-Bold.otf
```
