# Xiaoleng Industrial Skills

A modular skill collection for industrial technology education and video production.

## Modules

- `xiaoleng-industrial-video/` — production workflow and overall standards
- `xiaoleng-industrial-knowledge/` — industrial protocol knowledge and technical checks
- `xiaoleng-industrial-render/` — storyboards, animation and rendering guidance
- `xiaoleng-industrial-assets/` — character and industrial equipment assets
- `xiaoleng-industrial-poster/` — poster and SVG diagram specifications
- `xiaoleng-industrial-audio/` — narration and subtitle workflow
- `xiaoleng-industrial-quality/` — quality checks and acceptance criteria

## Source package

Imported from `xiaoleng-industrial-skills-v10.zip`. Original module files and their
individual version declarations are preserved. The repository import does not claim
that every production engine or automated quality gate is included or verified.

## 整理版：1.0.0

保留七个独立 Skill 目录。人物、设备、背景和待复核素材分开放置。使用素材前以注册表状态为准，缺图不使用其它设备替代。

- [仓库结构](docs/architecture.md)
- [版本矩阵](docs/version-matrix.md)
- [素材索引与核对](docs/asset-audit.md)
- [Engine 交付边界](docs/engine-boundary.md)

在 macOS 或 Linux 上用 Python 3.11 运行仓库检查：

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/validate_skills.py
python scripts/audit_assets.py
python -m unittest discover -s tests -v
```

这些检查不渲染视频、不生成配音，也不代表成片通过质量验收。
