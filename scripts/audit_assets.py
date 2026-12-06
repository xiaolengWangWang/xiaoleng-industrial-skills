"""Verify that the public catalog only points to reviewed assets."""
import csv
import hashlib
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / 'xiaoleng-industrial-assets'
FORMATS = {'.jpg': 'JPEG', '.png': 'PNG'}
FOLDERS = {'device': 'devices', 'character': 'characters',
           'background': 'backgrounds', 'quarantine': 'quarantine'}


def rows(root, name):
    with (root / 'assets' / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def asset(root, target, folder):
    rel = Path(target)
    if rel.parts[:2] != ('assets', folder) or len(rel.parts) != 3 or rel.suffix not in FORMATS:
        raise ValueError(f'Invalid {folder} asset: {target}')
    path = root / rel
    if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f'Missing or unsafe asset: {target}')
    return path


def audit(root=ROOT):
    files, originals, digests, sizes, canonical = {}, set(), {}, {}, Counter()
    for r in rows(root, 'asset_provenance.csv'):
        if r['original_path'] in originals:
            raise ValueError(f"Duplicate origin: {r['original_path']}")
        originals.add(r['original_path'])
        if r['disposition'] not in ('canonical', 'duplicate'):
            raise ValueError('Invalid disposition')
        path = asset(root, r['file_path'], FOLDERS[r['category']])
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != r['sha256']:
            raise ValueError(f'Hash mismatch: {path}')
        digests[path] = digest
        with Image.open(path) as im:
            if im.format != FORMATS[path.suffix] or im.size != (int(r['width']), int(r['height'])):
                raise ValueError(f'Format or dimensions mismatch: {path}')
            sizes[path] = im.size
            im.verify()
        files[path] = r['category']
        if r['disposition'] == 'canonical':
            canonical[path] += 1
    inventory = {p for p in (root / 'assets').rglob('*') if p.suffix.lower() in {'.jpg','.jpeg','.png','.webp','.gif','.svg'}}
    if set(files) != inventory or set(canonical) != inventory or any(x != 1 for x in canonical.values()):
        raise ValueError('Image inventory/provenance mismatch')
    device_paths, aliases, counts = {}, {}, Counter()
    for filename, key, kind in [('devices_registry.csv', 'device_id', 'device'),
                                ('characters_registry.csv', 'character_id', 'character')]:
        ids, referenced = set(), set()
        for r in rows(root, filename):
            ident = r[key]
            if not ident or ident in ids:
                raise ValueError(f'Duplicate/empty ID: {ident}')
            ids.add(ident)
            status = r.get('availability_status', r.get('status'))
            if kind == 'device' and status == 'missing' and not r['file_path']:
                continue
            if status != 'available':
                raise ValueError(f'Invalid status: {ident}')
            path = asset(root, r['file_path'], FOLDERS[kind])
            if path.stem != ident or files.get(path) != kind or path in referenced:
                raise ValueError(f'Catalog mismatch: {ident}')
            referenced.add(path)

            tier = r.get('resolution_tier')
            if kind == 'device':
                device_paths[ident] = path
                if r.get('alias_of'):
                    aliases[ident] = r['alias_of']
                if tier is not None:
                    if tier not in ('hd_1024', 'legacy', 'legacy_cleaned'):
                        raise ValueError(f'Invalid resolution tier: {ident}')
                    if tier == 'hd_1024' and sizes[path] != (1024, 1024):
                        raise ValueError(f'Invalid HD dimensions: {ident}')
                    counts[tier] += 1

            canvas = r.get('unified_size')
            if canvas is not None and (canvas != '640x880' or sizes[path] != (640, 880)):
                raise ValueError(f'Invalid character canvas: {ident}')
            digest = r.get('sha256_12')
            if digest is not None and digests[path][:12] != digest:
                raise ValueError(f'Catalog hash mismatch: {ident}')
            if tier is not None or canvas is not None:
                with Image.open(path) as image:
                    if image.mode != 'RGBA' or image.getchannel('A').getextrema()[0] == 255:
                        raise ValueError(f'Expected transparent PNG: {ident}')

        if referenced != {p for p in files if files[p] == kind}:
            raise ValueError(f'{kind} catalog does not cover its directory')

    for ident, target in aliases.items():
        target_path = device_paths.get(target)
        if target_path is None or target in aliases or digests[device_paths[ident]] != digests[target_path]:
            raise ValueError(f'Invalid device alias: {ident} → {target}')

    # Quarantine is a separate inventory. A corrected production identity can
    # reuse a historical image without making its old path selectable.
    published_hashes = set()
    alias_paths = {device_paths[ident] for ident in aliases}
    for path, kind in files.items():
        if path in alias_paths:
            continue
        key = (kind == 'quarantine', digests[path])
        if key in published_hashes:
            raise ValueError(f'Undeclared duplicate asset: {path}')
        published_hashes.add(key)

    return {
        'originals': len(originals), 'files': len(files), 'unique': len(set(digests.values())),
        'aliases': len(aliases), **Counter(files.values()), **counts,
    }


if __name__ == '__main__':
    print(audit())
