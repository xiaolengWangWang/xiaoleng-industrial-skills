# 小冷工业技术 Skill V10.5.0 / 工程运行与归档指南

## 架构说明（现行规范与归档运行解耦）

- **现行 7 个模块（根目录 `xiaoleng-industrial-*/`）**：覆盖知识策划、素材索引与选型、分镜编排、字幕时间轴、4K 海报/SVG 原理图与质量门禁验收。主线版本矩阵由仓库 `docs/version-matrix.json`（Bundle `1.1.1`）统一记录：
  - `10.5.2 / Engine 10.0.4` · `assets`，含现行素材与注册表
  - `10.5.0 / Engine 10.0.4` · `video`、`poster`、`render`、`audio`、`quality`
  - `10.4.0 / Engine 10.0.3` · `knowledge`
- **历史可还原运行版（`imports/v10.3.5/`，Engine V10.0.4）**：包含 7 个完整模块、113 个来源文件，可还原 106 个运行文件及 68 张归档原图；`imports/v10.3.4/` 保留部分导入记录。

## 1. 仓库结构与素材审计检查（仓库根目录，Python 3.11）

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/validate_skills.py
python -m runtime.asset_store
python scripts/audit_assets.py
python -m unittest discover -s tests -v
```

## 2. 还原 V10.3.5 本地运行版（Engine V10.0.4）

```sh
python3 -m runtime.asset_store
python3 imports/v10.3.5/assemble-runtime.py --check
python3 imports/v10.3.5/assemble-runtime.py --out ../xiaoleng-runtime-v10.3.5
cd ../xiaoleng-runtime-v10.3.5
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export XIAOLENG_FONT_PATH="/path/to/NotoSansCJKsc-Bold.otf"
python -m unittest discover -s tests -v
```

## 3. 常用渲染、海报与成片复核命令（在对应运行目录下执行）

```sh
# 分镜预览与编码示例
python scripts/reference_modbus_intro_v10.py --preview-only --out-dir ./out
python scripts/template_series_v10.py --preview-only --out-dir ./out
python scripts/template_series_v10.py --fps 30 --resolution 1440p --out-dir ./out

# 4K 知识海报
python scripts/v10_poster.py knowledge/modbus_data_areas.txt --out-dir ./posters
python scripts/v10_poster.py knowledge/kafka_partition.txt --out-dir ./posters

# 成品复核与人工评分绑定
python scripts/v10_release.py video.mp4 video.srt --review review.txt --out release_report.json
```

> 使用 `--audio-dir ./voice` 时必须提供真实逐句 WAV；缺失时仅输出无声待配音草稿（`silent_srt`）。1440p/4K 输出来自 1080p 画布放大，仓库 CI、引擎测试、分镜预览与成片评审须分别记录。
