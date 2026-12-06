# 小冷工业渲染引擎升级包（Engine V10.1.0）

本升级包面向 `Engine V10.0.4`（`imports/v10.3.5/` 还原目录），新增 4 个零外部重依赖的核心模块与 6 项回归单测，直接解决 **EP10–EP15 实片审核暴露的全部硬伤**，并全面对接 **V10.5.2 素材库**（26 张 `1024×1024` 设备图 + 12 款 `640×880` 透明底立绘）。

## 升级亮点
1. **`engine_v10_1/v10_1_canvas.py`（迈向 G08/G09）**：提供 `1080p` / `1440p` / `4k` 原生等比坐标缩放器 `NativeCanvas`（摆脱 1080p 放大）与帧内 `BBox` 边界/安全区碰撞检测 `check_collisions()`。
2. **`engine_v10_1/v10_1_assets.py`（对接 V10.5.2）**：读取 `devices_registry.csv` 的 `resolution_tier`，对 `legacy` 旧图自动限幅 `<= 1.5×`；12 款透明底立绘直接 Alpha 叠加（移除旧 `.jpg` Flood-Fill 路径）；内置 6 状态标准 Hex/频闪/降饱和度字典 `STATE_SPECS` 及企业模式零品牌强断言。
3. **`engine_v10_1/v10_1_tts.py`（根治 EP12 音画错位 + TTS 误读）**：强制 `cover_s <= 1.0s` 并由字幕时长自动反推各镜头起止点；内置工业术语防误读编译器 `compile_tts_text()`（`Modbus`→`莫德巴斯`、`RS-485`→`R S 四八五`、`VLAN`→`V兰`、连续十六进制报文自动断句）。
4. **`engine_v10_1/v10_1_validator.py`（根治 EP10/13/14/15 串集与漏卡）**：自动拦截“标题写四项但只渲染 3 张卡”（EP14）、“15 集系列中出现 12 集/6 集完结文案”（EP13/EP15）、下集预告未衔接以及缺字高危字符。

## 接入方式
将 `engine_v10_1/` 与 `tests/test_engine_v10_1.py` 复制到引擎运行目录，在渲染脚本入口调用 `build_synchronized_timeline()`、`validate_series_continuity()` 与 `AssetCatalogV105`，并运行 `python3 -m unittest discover -s tests -v` 验收。
