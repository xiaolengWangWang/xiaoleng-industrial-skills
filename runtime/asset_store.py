"""Restore the original paths of assets pinned to a specific repository commit."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tarfile
from tempfile import NamedTemporaryFile, TemporaryDirectory
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
CURRENT = "xiaoleng-industrial-assets/assets/"
DEFAULT_ASSETS = ROOT / CURRENT
REPOSITORY = "xiaolengWangWang/xiaoleng-industrial-assets"
MAX_ARCHIVE_BYTES = 99_000_000
CHUNK_BYTES = 1024 * 1024


def verify(path, digest):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular asset file: {path}")
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Asset differs from the pinned version: {path}")


def _read_bounded(stream, remaining_budget):
    chunks = []
    read_bytes = 0
    while True:
        chunk = stream.read(min(CHUNK_BYTES, remaining_budget - read_bytes + 1))
        if not chunk:
            break
        read_bytes += len(chunk)
        if read_bytes > remaining_budget:
            raise ValueError("Asset archive exceeded maximum allowed size")
        chunks.append(chunk)
    return b"".join(chunks), read_bytes


def _atomic_write(path, data, digest):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as target:
            tmp_path = Path(target.name)
            target.write(data)
            target.flush()
        if os.name == "posix":
            os.chmod(tmp_path, 0o644)
        if path.exists() or path.is_symlink():
            verify(path, digest)
            return
        os.replace(tmp_path, path)
        tmp_path = None
    finally:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


def download(revision, locations, stage):
    url = f"https://codeload.github.com/{REPOSITORY}/tar.gz/{revision}"
    prefix = f"xiaoleng-industrial-assets-{revision}/"
    remaining = {prefix + name: digest for digest, name in locations.items()}
    total = 0
    with urlopen(url, timeout=60) as response, tarfile.open(fileobj=response, mode="r|gz") as archive:
        for member in archive:
            if member.name not in remaining:
                continue
            digest = remaining.pop(member.name)
            if not member.isfile() or member.size < 0 or total + member.size >= MAX_ARCHIVE_BYTES:
                raise ValueError(f"Invalid asset archive entry: {member.name}")
            with archive.extractfile(member) as stream:
                budget = (MAX_ARCHIVE_BYTES - 1) - total
                data, read_bytes = _read_bounded(stream, budget)
            total += read_bytes
            path = stage / digest
            path.write_bytes(data)
            verify(path, digest)
            if not remaining:
                return
    raise ValueError(f"Missing {len(remaining)} blobs in asset commit {revision}")


def restore(*, current_only=False):
    scripts = ROOT / "scripts"
    revision = (scripts / "asset-revision.txt").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Expected an exact asset repository commit")
    manifest = json.loads((scripts / "asset-manifest.json").read_text(encoding="utf-8"))
    missing = defaultdict(list)
    for name, digest in manifest.items():
        if current_only and not name.startswith(CURRENT):
            continue
        path = ROOT / name
        if (not path.is_relative_to(ROOT) or not path.resolve().is_relative_to(ROOT)
                or ".." in Path(name).parts or not re.fullmatch(r"[0-9a-f]{64}", digest)):
            raise ValueError(f"Invalid asset manifest entry: {name}")
        if path.exists() or path.is_symlink():
            verify(path, digest)
        else:
            missing[digest].append(path)
    if not missing:
        return 0
    locations = json.loads((scripts / "asset-locations.json").read_text(encoding="utf-8"))
    with TemporaryDirectory(prefix="industrial-assets-") as tmp:
        stage = Path(tmp)
        download(revision, {digest: locations[digest] for digest in missing}, stage)
        for digest, paths in missing.items():
            data = (stage / digest).read_bytes()
            for path in paths:
                _atomic_write(path, data, digest)
    return sum(map(len, missing.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current-only", action="store_true", help="skip historical assets")
    args = parser.parse_args()
    print(f"Restored {restore(current_only=args.current_only)} asset files.")


if __name__ == "__main__":
    main()
