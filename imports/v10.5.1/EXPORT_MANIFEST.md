# 小冷工业技能包增量与同步导出（V10.5.1 / Engine V10.0.4）

本压缩包按 `xiaolengWangWang/xiaoleng-industrial-skills` 仓库目录结构打包，包含本次全部更新的 **6 个 Skill 目录**（共 79 个文件），可直接解压覆盖到本地仓库或 Gemini 技能目录。

## 包含模块与版本
| 目录名 | 版本（Skill / Engine） | 文件数 | 核心更新内容 |
| :--- | :--- | ---: | :--- |
| `xiaoleng-industrial-assets/` | `V10.5.1 / 10.0.4` | 64 | 47/47 完整设备图（含 20 张 1024×1024 透明 PNG + `kafka.png`）、12 款 `640×880` 透明立绘、新版 `1376×768` 深蓝背景、6 状态 Hex/动效参数与 JSON Schema |
| `xiaoleng-industrial-video/` | `V10.5.0 / 10.0.4` | 6 | 同步总控路由表版本矩阵与 `AssetManifest` 跨模块契约 |
| `xiaoleng-industrial-render/` | `V10.5.0 / 10.0.4` | 2 | 移除旧 `.jpg` 去黑底逻辑，接入 12 款透明立绘落位、6 状态参数与 `legacy <= 1.5x` 缩放上限 |
| `xiaoleng-industrial-poster/` | `V10.5.0 / 10.0.4` | 2 | 4K 海报优先选用 20 张 `hd_1024` 设备图与新版深蓝背景，对齐 6 状态 SVG 语义色值 |
| `xiaoleng-industrial-quality/` | `V10.5.0 / 10.0.4` | 3 | 更新 G02（12 款立绘/缩放检查）、企业模式零品牌强断言与 G07（20/47 `hd_1024` 诚实进度） |
| `xiaoleng-industrial-audio/` | `V10.5.0 / 10.0.4` | 2 | 内置剪映防误读替换表（`Modbus`→`莫德巴斯` 等）、十六进制报文断句规范与 `0.50s` 封面/切镜对齐检查 |

## 同步到本地 GitHub 仓库命令参考
```bash
# 1. 解压覆盖 6 个 Skill 目录到仓库根目录后，删除已被透明 PNG 替代的 6 个旧版 .jpg：
rm -f xiaoleng-industrial-assets/assets/mascot_01.jpg       xiaoleng-industrial-assets/assets/mascot_02.jpg       xiaoleng-industrial-assets/assets/mascot_04.jpg       xiaoleng-industrial-assets/assets/mascot_06.jpg       xiaoleng-industrial-assets/assets/mascot_08.jpg       xiaoleng-industrial-assets/assets/devices/kafka.jpg

# 2. 运行仓库校验与资产审计（同步更新 docs/version-matrix.json 后执行）：
python scripts/validate_skills.py
python scripts/audit_assets.py
python -m unittest discover -s tests -v
```
