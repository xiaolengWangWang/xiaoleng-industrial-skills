# 小冷 Skill V10.3.5 / Engine V10.0.4 使用说明

旧的 `v9_*.py` 模块已迁移为 `v10_*.py`，自定义剧集请同步更新 import；原有功能保持不变。本次在报文动态叙事基础上新增通用设备展示、顺序轮询和数据区动画。

本次交付七个完整版 Skill，包含所有源码和 PNG/JPG 图片。Gemini 网页若只接受 MD、PY、TXT、CSV，请只选择支持的文本文件及根目录 SKILL.md；完整运行包用于本地渲染，网页端直接导入图片的能力尚未验证。不要将图片改后缀伪装文本。

完整包解压后，在根目录准备Python、FFmpeg、FFprobe、CJK字体（可设置XIAOLENG_FONT_PATH），安装requirements.txt中的依赖。此安装步骤只在本地环境执行，Gemini受限环境不能保证可用。

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/template_series_v10.py --preview-only --out-dir ./out
python scripts/reference_modbus_v10.py --preview-only --out-dir ./out
python scripts/template_series_v10.py --fps 30 --resolution 1440p --out-dir ./out
python scripts/v10_poster.py knowledge/kafka_partition.txt --out-dir ./posters
```

`--audio-dir ./voice`使用实际逐句WAV，例如`voice/MQ01/01.wav`至`04.wav`，音频缺失会报错。音轨来自用户提供的合法来源；无音轨默认输出无声MP4和SRT。

注意：本次保留原40套设备素材和20套人物原像素，没有重绘、提高原始分辨率或声称真实词级同步。完整包的Python脚本需要本地素材和外部依赖运行。本版本未在Gemini账户实际导入测试。

### 第04集验证
```bash
python scripts/reference_modbus_v10.py --only MB04 --preview-only --fps 30 --resolution 1440p --out-dir ./out
python scripts/reference_modbus_v10.py --only MB04 --fps 30 --resolution 1440p --out-dir ./out
```
无逐句 WAV 时仅生成无声待配音版本；新字幕不能直接套用旧视频的完整音轨。

### 第01集与知识海报验证
```bash
python scripts/reference_modbus_intro_v10.py --preview-only --out-dir ./out
python scripts/reference_modbus_intro_v10.py --fps 30 --resolution 1440p --out-dir ./out
python scripts/v10_poster.py knowledge/modbus_data_areas.txt --out-dir ./posters
```
七个功能Skill分别注册，图片及本地运行组件合并使用同一个引擎。素材为原始40套设备及20套人物，原像素不变。

### 满分验收
先阅读 `VIDEO_QUALITY_STANDARD.md`，按 `references/release_review_template.txt` 填写真实成品审核记录。

Gemini 文件数量受限时，解压总包后逐个导入七个Skill；图片类型限制仍可能阻止上传。十一项门禁详见 SKILL.md；本次升级源码与验收规范。

## V10.3.5 / Engine V10.0.4 生产约束（本节优先于旧版本历史记录）
- 七个功能Skill共同使用同一运行时；模块化不是七套独立引擎。完整素材保留。Gemini若拒绝PNG/JPG/JSON，需要本地运行；不保证跨Skill自动调用或共享文件。
- 默认输出1440P、30fps，1080P/24fps只能作为用户明确选择的草稿。当前引擎仍以1080P绘制；1440P/4K是放大输出，记录 native_render=false，不可称原生高清或正式满分。G08尚未完成。禁止静默降低输出规格。
- 封面0.90秒，首句1.00秒，句间0.25秒，尾留0.50秒；旧音轨不能直接套用新时间轴。以真实分句WAV为准；未配音只输出无声草稿。字幕词典保护工业术语及ASCII标识、优先标点断行；长口播应策划为短语义句。词典不等于完整中文分词，短句独立时间戳和真实词级对齐仍未实现。
- 发布音轨目标 -16 LUFS ±1、真峰值≤-1 dBTP；双遍loudnorm，处理后保持PCM采样数，最终AAC成品重新测量，不达标拒绝发布。真实听审必须独立执行。
- 人物安全区：正文左/右24px，顶90px，底860px（1920×1080逻辑坐标）；片尾从首帧完整显示。人物边界约束不等于全帧图层碰撞检测。G09仍未完成。
- 工业设备展示以逻辑规则连接，不冒充现场物理拓扑；四大数据区补充常用功能码，保留设备点表限制。海报沿用同一知识定义；40套设备与20套人物原图完整保留，原生高清重绘G07尚未完成。
- G01–G06为基础能力；G07–G11均保留为强制发布要求。正式100分需G01–G11逐条PASS及证据，并通过成品媒体、响度、原生渲染、全帧布局和实际词级对齐检查。现有发布工具将未实现的验证标记not_run并拒绝正式满分；人工填100分不能绕过。全量视频尚未重编码。
