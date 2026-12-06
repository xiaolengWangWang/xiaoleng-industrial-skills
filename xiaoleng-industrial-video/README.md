# 小冷工业技术 Skill V10.4.0 / 本地引擎 Engine V10.0.3

## 架构说明（双轨解耦）

- **线上 7 个纯文本 Skill（V10.4.0）**：专用于对话端完成技术审校、知识对象建模、设备选型、分镜编排、SRT 字幕生成、4K 海报/SVG 原理图设计及 G01–G11 质量评审。不含 `.py` 脚本与二进制图片，避免文件超限或环境拦截。
- **本地渲染与素材完整包（Engine V10.0.3）**：所有原始设备/人物 PNG、封面 JPG 与 `scripts/v10_*.py`、`tests/` 归档于 Google Drive《小冷工业技术-V10.3.4-素材与完整包》与本地工作区。

## 本地渲染常用命令（仅在具备 Python + Pillow + fonttools + CJK 字体 + FFmpeg 的本地环境运行）

> 以下命令仅在对应的独立 Engine 包中可执行；本仓库不附带这些脚本。

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v

# 预览与编码示例
python scripts/template_series_v10.py --preview-only --out-dir ./out
python scripts/reference_modbus_intro_v10.py --preview-only --out-dir ./out
python scripts/reference_modbus_v10.py --only MB04 --fps 30 --resolution 1440p --out-dir ./out

# 4K 知识海报
python scripts/v10_poster.py knowledge/modbus_data_areas.txt --out-dir ./posters
python scripts/v10_poster.py knowledge/kafka_partition.txt --out-dir ./posters

# 成品复核与人工评分绑定
python scripts/v10_release.py video.mp4 video.srt --review review.txt --out release_report.json
```

> 使用 `--audio-dir ./voice` 时必须提供真实逐句 WAV（如 `voice/MQ01/01.wav`）；缺失时仅输出无声待配音草稿（`silent_srt`）。
