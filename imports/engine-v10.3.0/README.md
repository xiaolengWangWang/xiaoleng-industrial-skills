# 小冷工业渲染引擎 V10.3.0 增量归档

来源目录为 `xiaoleng-engine-v10-2`。包内版本以 `engine_v10_1/__init__.py` 的声明为准，历史迁移说明随原件保存。14 个原始文件的摘要见 [SHA256SUMS.txt](SHA256SUMS.txt)。

相较 V10.2.0，本包增加 30 fps 短片编码、4K PNG 海报、SVG 原理图和两个回归用例。双轨 SRT 写入改用上下文管理文件句柄。[V10.2.0 归档](../engine-v10.2.0/README.md)

## 复跑测试

准备 Python 3.11、Pillow、带 H.264 编码器的 FFmpeg、FFprobe 和中文字体。原始测试读取固定的素材路径。以下命令从仓库根目录执行，在临时目录使用 V10.5.2 原始素材布局。

```sh
repo="$(pwd)"
archive="$repo/imports/engine-v10.3.0"
fixture="$(mktemp -d)"
asset_parent="$fixture/artifacts/file_generation/ttl=63d/intermediate/xiaoleng-industrial-assets-updated"
mkdir -p "$asset_parent"
ln -s "$repo/imports/v10.5.2/xiaoleng-industrial-assets/assets" "$asset_parent/assets"

export XIAOLENG_FONT_PATH="/path/to/NotoSansCJKsc-Bold.otf"
cd "$fixture"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$archive" python -m unittest discover -s "$archive/tests" -v
```

12 项测试通过。实跑输出为 2 秒、60 帧的 1080p/30 H.264 短片、3840×2160 PNG 海报和可解析 SVG。原始测试读取文件和短片编码管道仍有 `ResourceWarning`，文件句柄警告保留在验收记录中。整集有声交付和全部成片门禁需另行实测。
