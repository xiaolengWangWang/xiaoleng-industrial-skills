"""Verify archived originals without rewriting any of them."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUMS = (
    "asset-optimization/v1.1.0", "asset-optimization/v1.2.0",
    "engine-v10.2.0", "engine-v10.3.0", "engine-v10.4.0", "v10.5.1", "v10.5.2",
)
KNOWN_MISSING = {
    f"xiaoleng-industrial-{module}-v10.3.4-full.zip"
    for module in ("assets", "audio", "knowledge", "quality", "render", "video")
}

def verify_one(root, name, digest):
    rel = Path(name)
    if rel.is_absolute() or ".." in rel.parts or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError(f"unsafe manifest entry: {name}")
    path = root / rel
    if any(p.is_symlink() for p in (path, *path.parents) if p != root and p.is_relative_to(root)) or not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"missing or unsafe archive file: {path}")
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            h.update(block)
    if h.hexdigest() != digest:
        raise ValueError(f"archive checksum mismatch: {path}")

def verify_archive(root):
    entries = {}
    for line in (root / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(r"([0-9a-f]{64}) [ *](.+)", line)
        if not match:
            raise ValueError(f"invalid checksum line in {root}")
        digest, name = match.groups()
        if name in entries:
            raise ValueError(f"duplicate checksum entry: {name}")
        verify_one(root, name, digest)
        entries[name] = digest
    if not entries:
        raise ValueError(f"empty manifest: {root}")
    return len(entries)

def audit(root=ROOT):
    imports = root / "imports"
    counts = {name: verify_archive(imports / name) for name in SUMS}
    partial = imports / "v10.3.4"
    expected = json.loads((partial / "SHA256.json").read_text(encoding="utf-8"))
    missing = set()
    for name, digest in expected.items():
        if not (partial / "archives" / name).exists():
            missing.add(name)
        else:
            verify_one(partial / "archives", name, digest)
    if missing != KNOWN_MISSING or len(expected) != 7:
        raise ValueError("partial archive status changed; review explicitly")
    counts["v10.3.4_present"] = len(expected) - len(missing)
    return {"verified": counts, "known_missing": sorted(missing),
            "v10.3.5": "checked separately by TestArchivedBundle"}

if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
