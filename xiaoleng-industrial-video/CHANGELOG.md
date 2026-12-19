# Changelog

## V10.6.3 / Engine V11.0.3

- 合入上游 `main`（`e5dc9ae`）新增的引擎 `episode` 视频交付物规范（`delivery.zip` 含同名 `.mp4`/`.srt`、`tts/`、`posters/`、`fields`/`focus` 字段详解图、静默空隙转场与设备缓入/链路段序光效说明）及 `examples/modbus_fc03_walkthrough.json` 五镜头运行示例。
- 沉淀 PROFINET 第 02 集（Wireshark 现场抓包排错）深度定制 4K 生产实践：修复 `render_poster()` 海报要点 `1. 1.` 重复编号（保留 `1.5 ms` 等小数），并将 `title <= 60` / `scope <= 85` 校验前移至 `validate_handoff()`。
- 扩充 `v10_1_tts.py` 与 `audio` 抓包防误读词表（`VLAN 0`→`V兰 零`、`PNIO-CM`、`pn_dcp`、`pn_io`、`eth.type`、`udp.port` 及大写独立词 `SPAN`/`TAP`）；`v10_2_srt_writer.py` 新增 `零 X ...` 展开十六进制串断行保护与抓包原子短语，隐藏配音轨采用 `TTS_MAX_CHARS_PER_LINE = 32`（画面显示轨维持 `24`）。
- `runtime/custom_motion.py` 与 `references/custom_motion_4k.md` 扩充 `PATTERN_CATALOG` 至 10 套高密原语（新增 6 套抓包排错模板），固化 5 条 4K 防遮挡硬规 `LAYOUT_SAFETY_RULES` 并新增 `build_custom_motion_audit()` 标准验收 JSON 构造器。
- 补充离线无头 Chromium 挂起时 `weasyprint` → `pypdfium2`（`scale=4.0`）出 4K PNG 的兜底路径，固化 12 文件 `xiaoleng_<slug>_custom_4k_v<ver>_pack.zip` 不覆盖归档与纯文件名 `SHA256SUMS.txt` 约定。

## V10.6.2 / Engine V11.0.2

- 沉淀 PROFINET 第 01 集深度定制 4K 生产实践：新增 `custom_motion` 独立定制动画轨与 `runtime/custom_motion.py`（4 套高密动画原语、`S=2` 原生 4K 逻辑缩放、`resize_aspect_fit` 缩放比审计、`1:1` 切片与 `H.264 High@L5.1`）。
- 新增 `pick_font()` 等宽混排中文回退与 `GlyphAuditDraw` 全帧运行时零缺字审计；升级 `balance_two_lines()` 支持中文标点与工业短语自然断行。
- 扩充 `v10_1_tts.py` 与 `audio` 防误读词表（`VLAN ID`、`Frame ID`、`DCE/RPC`、`APDU`、`TPID`/`TCI`/`PCP`/`DEI`/`VID`/`FCS`、`NRT`/`RTA`、`MRP`/`ICMP`/`UDP`/`ARP`、`Wireshark` 及大写独立词 `RT`/`AR`）。
- 明确 `custom_motion` 非固定模板验收口径、4K 定制合包命名与保留原 ZIP/1080p 规则，并在 `quality` 提醒正文及下集预告规避易引发歧义的“实战”营销词。

## V10.6.1 / Engine V11.0.1

- 对齐 Engine V11.0.1：字体按英文/数字/十六进制完整词断行、`.ttc`/`.otc` 简体字面自动识别与 `--font-index` 可选透传、频道模式 `stage_bg_dark_grid_16x9.jpg` 导出 `9x16_4k` 自动切用 `poster_bg_vertical_9x16.jpg`。
- 扩充双轨 SRT 防误读词表：`0x` 十六进制字面量（如 `0x8892` → `零 X 八八九二`）及 `IO`（大写独立词）、`DCP`、`LLDP`、`IRT`。
- 补录 `export_svg` 1–8 节点字数上限并修正 `assets` 示例超长节点名；将 `svg_diagram_spec.md` 升级至 V10.6.1 并统一六态 Hex、跨线桥弧、边界标签深色底罩与 4K 矢量导出规范。
- 在 `protocol_checklist.md` 新增 PROFINET IO 与 EtherCAT 核验要点，刷新旧参考页标题版本，并补充 `--assets-root` 离线校验与单集 ZIP / `SHA256SUMS.txt` 打包交付口径。

## V10.6.0 / Engine V11.0.0

- 七个现行 Skill 统一升级至 V10.6.0，运行层升级至 Engine V11.0.0（仓库根目录 `runtime/`）。
- 对齐素材库 v1.3.0：65/65 全量 `1024×1024` 透明底 `hd_1024` 设备图（62 独立 PNG + 3 兼容别名 `mobile`/`pc`/`sensor`）、12 款 `640×880` 透明底立绘与 4 张高清工业背景（`2720×1530` / `1530×2720`）。

## V10.5.0 / Engine V10.0.4

- 对齐 V10.5.2 素材版本、`AssetManifest` 与六态渲染参数。
- 将 12 款立绘路径、双轨字幕和各模块声明版本同步到正式目录。

## V10.4.0 / Engine V10.0.3
- 全面升级为对话端纯规范 7 模块架构：彻底剥离各子 Skill 中的可执行 `.py` 脚本与大体积二进制图片，消除在线环境展开报错。
- 原 V10.3.4 完整素材包与本地渲染引擎包统一备份至 Google Drive，与在线轻量化 Skill 实现双轨解耦。
- 总控新增显式双人设开关（小冷频道 IP 模式 vs 企业中性交付模式）与跨模块标准数据契约（`KnowledgeObject`、`StoryboardSpec`、`GateChecklist`）。
- 将原脚本中的协议校验逻辑、时间轴公式、三规格海报排版、14 套动画模板与 G01–G11 门禁评分规则全面内化为可读 Markdown 规范。

## V10.3.4 / Engine V10.0.3
- 将全部 11 项视频质量门禁及证据标准纳入 SKILL.md。
- 新增 Gemini 单文件导入方式，保留完整本地部署及图片。

## V10.3.3 / Engine V10.0.3
- 增加视频成品 100 分验收标准及 SHA256 绑定人工审阅机制。
- 增加旧模板重点文字/片尾安全区、方向标记、关键阶段抽检及 SRT 与分镜一致性。
