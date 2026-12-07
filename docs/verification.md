# 验证与发布

## 仓库检查

在仓库根目录使用 Python 3.11。GitHub Actions 在推送和 PR 中执行容量检查、素材校验和回归测试。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --only-binary=:all: --require-hashes -r requirements-dev.lock
python scripts/check_dependency_lock.py
python -m pip check
python scripts/check_capacity.py
python scripts/restore_archives.py
python -m runtime.asset_store
python scripts/audit_archives.py
python scripts/validate_skills.py
python scripts/audit_assets.py
python -m unittest discover -s tests -v
```

| 检查 | 核验内容 |
| --- | --- |
| `validate_skills.py` | 七个现行 Skill 的结构、入口元数据、版本与本地引用 |
| `audit_assets.py` | 素材尺寸、图片格式、透明通道、SHA-256、设备别名和注册表覆盖 |
| `unittest` | 版本漂移、待复核素材限制、兼容别名、正式素材与 V10.5.2 原件对照，以及 V10.3.5 归档完整性 |

两仓按 Git 跟踪文件的展开字节数计量。80 MB 发出预警，90 MB 计算 SHA-256 并报告重复文件体积，达到 99 MB 时容量检查失败。复用历史素材或发布新的素材版本时，先在素材仓库验证对应提交，再同步本仓库的 `scripts/asset-revision.txt`、`scripts/asset-manifest.json` 和 `scripts/asset-locations.json`。

## 历史运行版回归

`restore_archives.py` 从固定的轻量代码快照恢复历史源码、说明和校验表，`runtime.asset_store` 恢复固定版本的图片和原始 ZIP。前者逐文件核对 SHA-256，恢复后可离线复跑。被移出的历史目录也可以从 [v1.1.1 标签](https://github.com/xiaolengWangWang/xiaoleng-industrial-skills/tree/v1.1.1/imports) 查看。

还原 V10.3.5 并安装它的依赖后，在运行目录执行 `python -m unittest discover -s tests -v`。本机使用 Noto Sans CJK SC Bold 复跑通过 65 项测试。原始报告另外记录了五集分镜预渲染和一次配音响度处理，验收范围以报告为准。[运行步骤](quickstart.md) · [原始验收记录](../imports/v10.3.5/VALIDATION.md)

## 成片验收

1. 确认工业知识、报文、位宽、权限和技术来源，与分镜及字幕复用同一知识依据。
2. 对有声成片检查真实逐句音频、完整字幕、视频解码和黑屏，并复核成片实际响度和画面。
3. 记录 `G01–G11` 各项状态及证据。用成品 MP4 和 SRT 的 SHA-256 绑定审核记录。
4. 依据实际证据和人工复核给出发布结论。存在失败、未运行或证据缺失的门禁时，成片不能标为 100 分正式发布。

仓库 CI、引擎测试、分镜预览和成片评审分别记录。门禁定义、评分权重和复核入口以质量模块为准。[质量标准](../xiaoleng-industrial-quality/references/quality_standard.md) · [审核入口](../xiaoleng-industrial-quality/SKILL.md)

提交成片签名证据时，从仓库根目录使用 `python -m runtime.cli review`。该命令统一校验审核者签名、证据哈希、成片与自动检查结果。逐项说明见[证据包格式](../runtime/README.md#发布证据包)。
