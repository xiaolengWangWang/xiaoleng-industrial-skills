# 快速开始

## 按目标选择版本

| 目标 | 从哪里开始 |
| --- | --- |
| 依据现行规范策划内容 | 从总控确定任务范围，再进入对应模块的 `SKILL.md`。[总控 Skill](../xiaoleng-industrial-video/SKILL.md) |
| 检查仓库结构、引用和素材索引 | 隔离安装维护依赖，运行仓库检查。[仓库检查](verification.md) |
| 在本地复现 V10.3.5 渲染 | 还原其配套 Engine V10.0.4，用该归档的素材、脚本和配置运行。[完整归档](../imports/v10.3.5/README.md) |

## 运行现行示例

使用 Python 3.11。在 macOS 或 Linux 终端执行：

```sh
git clone https://github.com/xiaolengWangWang/xiaoleng-industrial-skills.git
cd xiaoleng-industrial-skills
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install --only-binary=:all: --require-hashes -r requirements-dev.lock
python -m runtime.cli validate job examples/modbus_fc03_draft.json
python -m runtime.cli draft examples/modbus_fc03_draft.json --out build/modbus-fc03
```

Windows PowerShell 可用 `py -3.11 -m venv .venv` 创建环境，后续用 `.venv\Scripts\python.exe` 执行安装和运行命令。

首次运行会下载并校验现行素材。示例输出双轨 SRT 和 `manifest.json`，其中 `status` 为 `draft`，`release_eligible` 为 `false`。重复运行时请指定一个新输出目录。生成海报或 MP4 所需的字体、FFmpeg 和命令见[运行层说明](../runtime/README.md)。

## 频道与企业交付样例

- [频道 Modbus FC03](../examples/modbus_fc03_channel.json) 使用高清设备图、登记背景和透明立绘。
- [企业 EMQX → Telegraf → Kafka](../examples/emqx_telegraf_kafka_enterprise.json) 使用中性背景、`mascot: null`，句间停顿为 1.50 和 2.00 秒。

使用 `runtime.cli episode` 各渲染一次，再用 `runtime.cli inspect` 核对双轨字幕、媒体解码和帧数。CI 复跑这两份草稿，人工评分与签名验收仍以实际交付证据为准。

## 下载素材

在仓库根目录运行 `python -m runtime.asset_store --current-only` 可预取现行素材。使用默认素材目录验证任务或渲染时，`python -m runtime.cli` 会自动下载缺失文件。全部素材下载后可离线复用。已有文件若与当前固定版本不符，先将该文件移出素材目录，再重新运行下载。

## 还原 V10.3.5

准备 Python 3.11、FFmpeg、FFprobe 和中文粗体。运行版在 macOS 上以 Noto Sans CJK SC Bold 通过 65 项测试。其他字体还须确认包含分镜使用的字形，例如 `✓`。

从仓库根目录执行下列命令。目标目录应尚未创建。现行示例和历史运行版各自使用独立的 Python 虚拟环境。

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

## 生成五镜头图文讲解

[FC03 完整示例](../examples/modbus_fc03_walkthrough.json) 用同一组请求和响应生成知识海报、字段详解图和 41 秒无声字幕视频。先设置 `XIAOLENG_FONT_PATH` 指向支持中文的字体文件，输出目录需为新目录。

```sh
python3 -m runtime.cli draft examples/modbus_fc03_walkthrough.json --poster --font "$XIAOLENG_FONT_PATH" --out fc03-images
python3 -m runtime.cli episode examples/modbus_fc03_walkthrough.json --font "$XIAOLENG_FONT_PATH" --out fc03-video
python3 -m runtime.cli inspect fc03-video
```

在 `storyboard.shots` 的任一镜头中加入可选的 `fields`，按展示顺序填写 1 至 6 个字段。每个字段必须有名称和数值，数值使用字符串以保留前导零。将正在讲解的字段设为 `"focus": true`，图片和视频就会用金色下划线标出它。

```json
"fields": [
  {"label": "功能码", "value": "03"},
  {"label": "数据字节数", "value": "04", "focus": true}
]
```

`draft --poster` 会将有字段的镜头按原序号汇总为 `details_1.png` 等，每页最多五个镜头。字段和报文由作者提供，渲染器不推断协议含义。示例测试会核对报文字节、CRC 和解码值。

`episode` 会同时生成三种海报和同名外挂字幕，直接分享 `fc03-video/delivery.zip` 即可。压缩包中 MP4 与显示 SRT 同名，配音字幕和海报分别在 `tts/`、`posters/`。视频已内嵌画面字幕，播放时可关闭重复的外挂显示。仅需图片时使用 `draft --poster`。
