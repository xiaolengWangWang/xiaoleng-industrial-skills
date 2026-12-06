# 小冷工业素材优化交付包（v1.1.0）

本包包含基于 `user:xiaoleng-industrial-assets` 现有 52 张素材的全面质检结果、格式清洗产物、缺失设备补全图与核心高清重绘素材。

## 目录说明
- `asset_quality_audit.csv`：全部 52 张原素材的分辨率、格式编码、透明通道、边框背景与 SHA-256 重复度质检清单。
- `cleaned_format/`：5 张黑底 JPG 人物立绘（`mascot_01/02/04/06/08.png`）与 `kafka.png` 经边缘 Flood-Fill 去背后的透明底 RGBA PNG。
- `missing_devices_new/`：按 2.5D 青金工业风新生成的 4 张缺失设备透明底 PNG（`pressure_gauge.png`、`pressure_transmitter.png`、`vibration_sensor.png`、`rdbms.png`，1024×1024）。
- `hd_core_redraws/`：高清重绘的 16:9 深蓝工业背景（`cover_bg_industrial_16x9.jpg`，1376×768）与 4 张高频核心设备透明底 PNG（`plc.png`、`hmi.png`、`gateway.png`、`switch.png`，1024×1024）。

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
| `hd_core_redraws/cover_bg_industrial_16x9.jpg` | 1376×768 | N/A (背景图) | `3039fe22bb46` |
| `hd_core_redraws/gateway.png` | 1024×1024 | 61.8% | `5319db0e305d` |
| `hd_core_redraws/hmi.png` | 1024×1024 | 54.8% | `2585a3ad007f` |
| `hd_core_redraws/plc.png` | 1024×1024 | 55.4% | `3a1400cad183` |
| `hd_core_redraws/switch.png` | 1024×1024 | 60.8% | `2ce561fec4c5` |
