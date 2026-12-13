"""Validate the seven independent skills and their declared versions."""
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MODULES = {f'xiaoleng-industrial-{x}' for x in
           ('assets', 'audio', 'knowledge', 'poster', 'quality', 'render', 'video')}
VERSION = r'\d+\.\d+\.\d+'
LINK = re.compile(r'\[[^\]]+\]\(([^ )]+)\)')
LOCAL = re.compile(r'`((?:assets|references)/[^/`\s]+(?:/[^/`\s]+)*)`')
MATRIX_ROW = re.compile(r'^\|\s*(xiaoleng-industrial-[a-z]+)\s*\|\s*(' + VERSION + r')\s*\|\s*(' + VERSION + r')\s*\|$', re.M)


def _check_version_matrix_md(root, declared):
    md_path = root / 'docs/version-matrix.md'
    if not md_path.is_file():
        raise ValueError('Missing docs/version-matrix.md')
    rows = {m.group(1): {'skill': m.group(2), 'engine': m.group(3)}
            for m in MATRIX_ROW.finditer(md_path.read_text(encoding='utf-8'))}
    if rows != declared:
        raise ValueError('docs/version-matrix.md version mismatch with docs/version-matrix.json')


def validate(root=ROOT):
    manifest = json.loads((root / 'docs/version-matrix.json').read_text(encoding='utf-8'))
    declared = manifest['modules']
    if set(declared) != MODULES or not re.fullmatch(VERSION, manifest['bundle']):
        raise ValueError('Unexpected bundle or module manifest')
    if (root / 'BUNDLE_VERSION.txt').read_text().strip() != manifest['bundle']:
        raise ValueError('Bundle version mismatch')
    _check_version_matrix_md(root, declared)
    actual = {p.parent.name for p in root.glob('*/SKILL.md')}
    if actual != MODULES:
        raise ValueError(f'Unexpected skill set: {actual ^ MODULES}')
    for module in sorted(MODULES):
        path = root / module / 'SKILL.md'
        source = path.read_text(encoding='utf-8')
        front = re.fullmatch(r'---\n(.*?)\n---\n(.*)', source, re.S)
        if not front or not front[2].strip():
            raise ValueError(f'{path}: missing front matter/body')
        meta = yaml.safe_load(front[1])
        if not isinstance(meta, dict) or meta.get('name') != module or not isinstance(meta.get('description'), str):
            raise ValueError(f'{path}: metadata mismatch')
        versions = re.search(r'[（(]V('+VERSION+r') / Engine V('+VERSION+r')[）)]', meta['description'])
        expected = declared[module]
        if not versions or versions.groups() != (expected['skill'], expected['engine']):
            raise ValueError(f'{path}: version mismatch')
        if not re.search(r'^# .+ V'+re.escape(expected['skill'])+r'$', front[2], re.M):
            raise ValueError(f'{path}: title version mismatch')
        links = LOCAL.findall(front[2]) + LINK.findall(front[2])
        for target in links:
            if '://' in target or target.startswith(('#', 'mailto:')):
                continue
            candidate = (path.parent / target.split('#', 1)[0]).resolve()
            if not candidate.is_relative_to(root.resolve()) or not candidate.exists():
                raise ValueError(f'{path}: missing local reference {target}')
    video = root / 'xiaoleng-industrial-video'
    for name,key in [('VERSION.txt','skill'),('ENGINE_VERSION.txt','engine')]:
        if (video / name).read_text().strip().removeprefix('V') != declared[video.name][key]:
            raise ValueError(f'{name}: version mismatch')
    return len(actual)


if __name__ == '__main__':
    print(f'{validate()} skills passed structure, reference and version checks')
