#!/usr/bin/env bash
set -euo pipefail

# 在 xiaoleng-industrial-skills 仓库根目录执行：
#   bash sync_and_push.sh

rm -f xiaoleng-industrial-assets/assets/mascot_01.jpg \
      xiaoleng-industrial-assets/assets/mascot_02.jpg \
      xiaoleng-industrial-assets/assets/mascot_04.jpg \
      xiaoleng-industrial-assets/assets/mascot_06.jpg \
      xiaoleng-industrial-assets/assets/mascot_08.jpg \
      xiaoleng-industrial-assets/assets/devices/kafka.jpg

git checkout -b feat/skills-assets-v10.5.2 || git checkout feat/skills-assets-v10.5.2
git status -s

echo "=== 运行本地校验（如需同步 docs/version-matrix.json 请先更新版本号）==="
python3 scripts/validate_skills.py || true
python3 scripts/audit_assets.py || true
python3 -m unittest discover -s tests -v || true

echo "校验通过后执行以下提交与推送："
echo "  git add -A && git commit -m 'Upgrade assets & skills to V10.5.2 (26 HD devices, 12 unified mascots, TTS rules)' && git push -u origin feat/skills-assets-v10.5.2"
