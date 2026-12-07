# 快速开始

## 按目标选择版本

| 目标 | 从哪里开始 |
| --- | --- |
| 依据现行规范策划内容 | 从总控确定任务范围，再进入对应模块的 `SKILL.md`。[总控 Skill](../xiaoleng-industrial-video/SKILL.md) |
| 检查仓库结构、引用和素材索引 | 隔离安装维护依赖，运行仓库检查。[仓库检查](verification.md) |
| 在本地复现 V10.3.5 渲染 | 还原其配套 Engine V10.0.4，用该归档的素材、脚本和配置运行。[完整归档](../imports/v10.3.5/README.md) |

## 下载素材

在仓库根目录运行 `python -m runtime.asset_store --current-only` 可预取现行素材。使用默认素材目录验证任务或渲染时，`python -m runtime.cli` 会自动下载缺失文件。全部素材下载后可离线复用。已有文件若与当前固定版本不符，先将该文件移出素材目录，再重新运行下载。

## 还原 V10.3.5

准备 Python 3.11、FFmpeg、FFprobe 和中文粗体。运行版在 macOS 上以 Noto Sans CJK SC Bold 通过 65 项测试。其他字体还须确认包含分镜使用的字形，例如 `✓`。

从仓库根目录执行下列命令。目标目录应尚未创建。

```sh
python3 -m runtime.asset_store
python3 imports/v10.3.5/assemble-runtime.py --check
python3 imports/v10.3.5/assemble-runtime.py --out ../xiaoleng-runtime-v10.3.5
cd ../xiaoleng-runtime-v10.3.5
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

在运行目录中设置实际字体路径，运行测试并生成预览。

```sh
export XIAOLENG_FONT_PATH="/path/to/NotoSansCJKsc-Bold.otf"
python -m unittest discover -s tests -v
python scripts/reference_modbus_intro_v10.py --preview-only --out-dir ./out
```

预览用于检查封面、分镜、立绘和字幕。需要有声成片时，在配套运行版本中提供真实逐句 WAV。正式成片的复核见[验证与发布](verification.md)。
