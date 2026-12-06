# 小冷工业渲染引擎 V10.4.0 增量归档

来源为 `xiaoleng-engine-v10-3`。版本以 `engine_v10_1/__init__.py` 的声明为准，历史迁移说明与 16 个原始文件均按原样保存。[SHA-256 清单](SHA256SUMS.txt)

相较 V10.3.0，本版增加简体中文粗体与等宽字体选用、字幕术语断行保护、关键词高亮、边框呼吸效果、卡片焦点和音频混入函数。[V10.3.0 归档](../engine-v10.3.0/README.md)

## 复跑测试

准备 Python 3.11、Pillow、FFmpeg、FFprobe 和 Noto Sans CJK SC Bold。从仓库根目录执行下列命令，用 V10.5.2 归档素材复现原始测试的目录结构。

```sh
repo="$(pwd)"
archive="$repo/imports/engine-v10.4.0"
fixture="$(mktemp -d)"
asset_parent="$fixture/artifacts/file_generation/ttl=63d/intermediate/xiaoleng-industrial-assets-updated"
mkdir -p "$asset_parent"
ln -s "$repo/imports/v10.5.2/xiaoleng-industrial-assets/assets" "$asset_parent/assets"

export XIAOLENG_FONT_PATH="/path/to/NotoSansCJKsc-Bold.otf"
cd "$fixture"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$archive" python -m unittest discover -s "$archive/tests" -v
```

14 项原始测试通过。另用 2 秒合成 WAV 验证了 H.264 视频和 AAC 音轨的封装。测试覆盖示例及回归场景。实际响度、真实配音和整集发布门禁需要用成片另行验收。原始测试及编码路径仍会报告文件句柄 `ResourceWarning`。
