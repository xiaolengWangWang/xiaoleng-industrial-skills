# 小冷工业技术总套件 V10.3.5

Skill V10.3.5，Engine V10.0.4。本目录归档完整的历史版本，入口与仓库根目录的现行模块分别维护。

| 模块 | 入口 |
| --- | --- |
| 总控与任务编排 | [xiaoleng-industrial-video](xiaoleng-industrial-video/SKILL.md) |
| 工业知识与协议校验 | [xiaoleng-industrial-knowledge](xiaoleng-industrial-knowledge/SKILL.md) |
| 分镜与动画渲染 | [xiaoleng-industrial-render](xiaoleng-industrial-render/SKILL.md) |
| 设备、人物与品牌素材 | [xiaoleng-industrial-assets](xiaoleng-industrial-assets/SKILL.md) |
| 海报与原理图 | [xiaoleng-industrial-poster](xiaoleng-industrial-poster/SKILL.md) |
| 字幕与配音 | [xiaoleng-industrial-audio](xiaoleng-industrial-audio/SKILL.md) |
| 质量验收 | [xiaoleng-industrial-quality](xiaoleng-industrial-quality/SKILL.md) |

从仓库根目录检查来源文件并还原到一个新目录：

```sh
python3 imports/v10.3.5/assemble-runtime.py --check
python3 imports/v10.3.5/assemble-runtime.py --out ../xiaoleng-runtime-v10.3.5
```

还原目录应包含原始运行包的 106 个文件。进入该目录后按运行版 `README.md` 安装依赖并运行测试。本地渲染需要 FFmpeg、FFprobe 和中文字体。可将 `XIAOLENG_FONT_PATH` 指向支持中文及 `✓` 的粗体字体，例如 Noto Sans CJK SC Bold。本次在 macOS 配置该字体后，运行版 65 项测试全部通过。有声成片另外需要真实逐句 WAV。

原始总包 `xiaoleng-industrial-v10.3.5-master.zip` 的交付文件摘要记录在 [SOURCE_SHA256SUMS.txt](SOURCE_SHA256SUMS.txt)。归档保留七个模块的 113 个解包文件，其中有 68 张原始图片。[manifest.json](manifest.json) 记录目录内文件摘要和运行包路径映射，运行文件按清单从模块还原。

原始验收报告列出了已运行的测试、预渲染和未完成的 G07–G11 项。图片保持原始字节，Gemini 网页导入和整集重新编码仍待验证。[原始验收报告](VALIDATION.md)
