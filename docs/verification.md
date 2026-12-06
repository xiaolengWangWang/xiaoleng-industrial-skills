# 验证与发布

## 仓库检查

在仓库根目录使用 Python 3.11。GitHub Actions 在推送和 PR 中执行相同的三项检查。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/validate_skills.py
python scripts/audit_assets.py
python -m unittest discover -s tests -v
```

| 检查 | 核验内容 |
| --- | --- |
| `validate_skills.py` | 七个现行 Skill 的结构、入口元数据、版本与本地引用 |
| `audit_assets.py` | 素材尺寸、图片格式、透明通道、SHA-256、设备别名和注册表覆盖 |
| `unittest` | 版本漂移、待复核素材限制、兼容别名、正式素材与 V10.5.2 原件对照，以及 V10.3.5 归档完整性 |

## 历史运行版回归

还原 V10.3.5 并安装它的依赖后，在运行目录执行 `python -m unittest discover -s tests -v`。本机使用 Noto Sans CJK SC Bold 复跑通过 65 项测试。原始报告另外记录了五集分镜预渲染和一次配音响度处理，验收范围以报告为准。[运行步骤](quickstart.md) · [原始验收记录](../imports/v10.3.5/VALIDATION.md)

## 成片验收

1. 确认工业知识、报文、位宽、权限和技术来源，与分镜及字幕复用同一知识依据。
2. 对有声成片检查真实逐句音频、完整字幕、视频解码和黑屏，并复核成片实际响度和画面。
3. 记录 `G01–G11` 各项状态及证据。用成品 MP4 和 SRT 的 SHA-256 绑定审核记录。
4. 依据实际证据和人工复核给出发布结论。存在失败、未运行或证据缺失的门禁时，成片不能标为 100 分正式发布。

仓库 CI、引擎测试、分镜预览和成片评审分别记录。门禁定义、评分权重和复核入口以质量模块为准。[质量标准](../xiaoleng-industrial-quality/references/quality_standard.md) · [审核入口](../xiaoleng-industrial-quality/SKILL.md)
