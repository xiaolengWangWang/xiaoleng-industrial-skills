# 小冷工业渲染引擎 V10.2.0 增量归档

来源目录为 `xiaoleng-engine-v10`。版本以 `engine_v10_1/__init__.py` 的声明为准。归档保留 11 个原始文件，包括画布与布局检查、资产索引、TTS 文本处理、双轨 SRT、单帧渲染及部分成片检查。[原始迁移说明](ENGINE_V10_1_MIGRATION.md)

在本目录运行 `sha256sum -c SHA256SUMS.txt` 可复核全部原始文件。

## 复跑原始测试

准备 Python 3.11、Pillow 和支持中文字形的字体。成片探测函数另外依赖 FFmpeg 和 FFprobe。原始测试按固定素材目录读取文件，以下命令用 V10.5.2 归档素材在临时目录中复现该布局。请从仓库根目录执行。

```sh
repo="$(pwd)"
archive="$repo/imports/engine-v10.2.0"
fixture="$(mktemp -d)"
asset_parent="$fixture/artifacts/file_generation/ttl=63d/intermediate/xiaoleng-industrial-assets-updated"
mkdir -p "$asset_parent"
ln -s "$repo/imports/v10.5.2/xiaoleng-industrial-assets/assets" "$asset_parent/assets"

export XIAOLENG_FONT_PATH="/path/to/NotoSansCJKsc-Bold.otf"
cd "$fixture"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$archive" python -m unittest discover -s "$archive/tests" -v
```

10 项原始测试通过。双轨 SRT 测试会记录文件句柄未显式关闭的 `ResourceWarning`。另用同一套归档素材生成并校验了 1440p 和 4K 单帧 PNG。该验证覆盖单帧和回归用例，整集有声编码、画面全帧检查和完整发布门禁仍需实际成片证据。

当前正式素材的背景位于 `assets/backgrounds/`。原始单帧渲染器查找素材根目录下的背景，复跑上述测试时使用归档自带的路径布局。正式运行版本和工程验收入口见[Engine 交付边界](../../docs/engine-boundary.md)。
