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
Imported from `xiaoleng-industrial-skills-v10.zip`. Original module files and their individual version declarations are preserved. This repository does not include or certify every external production engine.

## Repository bundle v1.0.0
Seven independent Skill directories are retained. Assets are separated into backgrounds, characters, devices and quarantine. Production selection must follow the registries and review status.

- [Repository architecture](docs/architecture.md)
- [Version matrix](docs/version-matrix.md)
- [Asset provenance audit](docs/asset-audit.md)
- [Asset quality plan](docs/asset-quality-plan.md)
- [Engine delivery boundary](docs/engine-boundary.md)

## Validation
Python 3.11:
```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/validate_skills.py
python scripts/audit_assets.py
python -m unittest discover -s tests -v
```
These checks validate repository metadata and references only. They do not render videos or certify visual production quality.
