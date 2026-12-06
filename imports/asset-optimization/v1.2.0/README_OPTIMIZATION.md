# 小冷工业素材优化交付包（v1.2.0 完整版）

本包包含基于 `user:xiaoleng-industrial-assets` 现有 52 张素材的全面质检结果、6 张格式/透明底清洗产物、4 张缺失设备补全图以及 11 张高频核心素材高清重绘（1 张 16:9 深蓝背景 + 10 张 1024×1024 2.5D 核心设备图）。

## 目录说明
- `asset_quality_audit.csv`：全部 52 张原素材的分辨率、格式编码、透明通道、边框背景与 SHA-256 重复度质检清单。
- `cleaned_format/`：5 张黑底 JPG 人物立绘（`mascot_01/02/04/06/08.png`）与 `kafka.png` 经边缘 Flood-Fill 去背后的透明底 RGBA PNG。
- `missing_devices_new/`：按 2.5D 青金工业风新生成的 4 张缺失设备透明底 PNG（`pressure_gauge.png`、`pressure_transmitter.png`、`vibration_sensor.png`、`rdbms.png`，1024×1024）。
- `hd_core_redraws/`：高清重绘的 16:9 深蓝工业背景（`cover_bg_industrial_16x9.jpg`，1376×768）及 10 张高频核心设备透明底 PNG（`plc`、`hmi`、`gateway`、`switch`、`vfd`、`scada`、`mqtt_broker`、`boiler`、`heat_exchanger`、`circ_pump`，均为 1024×1024）。

## 文件校验清单（SHA-256）
| 文件路径 | 尺寸 | 透明像素占比 | SHA-256 (前12位) |
| :--- | :--- | :--- | :--- |
| `cleaned_format/kafka.png` | 566×377 | 42.9% | `00d02b51baf3` |
| `cleaned_format/mascot_01.png` | 379×566 | 50.5% | `8dedb60cc2f6` |
| `cleaned_format/mascot_02.png` | 277×567 | 39.6% | `520968f6945f` |
| `cleaned_format/mascot_04.png` | 321×570 | 50.8% | `851bd90eeb3b` |
| `cleaned_format/mascot_06.png` | 286×661 | 51.0% | `fe4f6034a97b` |
| `cleaned_format/mascot_08.png` | 340×661 | 60.4% | `8249ee61d008` |
| `missing_devices_new/pressure_gauge.png` | 1024×1024 | 62.4% | `b11494d58260` |
| `missing_devices_new/pressure_transmitter.png` | 1024×1024 | 61.3% | `4e2b8769aabe` |
| `missing_devices_new/rdbms.png` | 1024×1024 | 63.4% | `085e1532138e` |
| `missing_devices_new/vibration_sensor.png` | 1024×1024 | 75.5% | `4a86685e5c02` |
| `hd_core_redraws/boiler.png` | 1024×1024 | 63.3% | `8def418f0b80` |
| `hd_core_redraws/circ_pump.png` | 1024×1024 | 62.5% | `b74c7e346856` |
| `hd_core_redraws/cover_bg_industrial_16x9.jpg` | 1376×768 | N/A (背景图) | `3039fe22bb46` |
| `hd_core_redraws/gateway.png` | 1024×1024 | 61.8% | `5319db0e305d` |
| `hd_core_redraws/heat_exchanger.png` | 1024×1024 | 56.2% | `17b7e4f97a23` |
| `hd_core_redraws/hmi.png` | 1024×1024 | 54.8% | `2585a3ad007f` |
| `hd_core_redraws/mqtt_broker.png` | 1024×1024 | 58.6% | `9db7f5212d88` |
| `hd_core_redraws/plc.png` | 1024×1024 | 55.4% | `3a1400cad183` |
| `hd_core_redraws/scada.png` | 1024×1024 | 64.4% | `e31cf0ec4851` |
| `hd_core_redraws/switch.png` | 1024×1024 | 60.8% | `2ce561fec4c5` |
| `hd_core_redraws/vfd.png` | 1024×1024 | 55.8% | `b7fba8341ab2` |
