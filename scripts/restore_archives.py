"""Rehydrate archived sources for historical checks from a pinned GitHub snapshot."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tarfile
from tempfile import NamedTemporaryFile, TemporaryDirectory
from urllib.request import urlopen

from audit_archives import ROOT, verify_one


def restore():
    snapshot = json.loads((ROOT / "scripts/archive-snapshot.json").read_text(encoding="utf-8"))
    revision = snapshot["commit"]
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Expected an exact archive commit")
    repo = "xiaoleng-industrial-skills"
    prefix = f"{repo}-{revision}/"
    missing = {}
    for name, digest in snapshot["files"].items():
        path = ROOT / name
        if (not path.is_relative_to(ROOT / "imports") or ".." in Path(name).parts
                or not path.resolve().is_relative_to(ROOT / "imports")
                or not re.fullmatch(r"[a-f0-9]{64}", digest)):
            raise ValueError(f"Invalid historical archive path: {name}")
        if path.exists() or path.is_symlink():
            verify_one(ROOT, name, digest)
        else:
            missing[prefix + name] = (name, digest)
    if not missing:
        return 0

    url = f"https://codeload.github.com/xiaolengWangWang/{repo}/tar.gz/{revision}"
    verified = {}
    with TemporaryDirectory(prefix="industrial-history-") as tmp:
        cache = Path(tmp)
        with urlopen(url, timeout=60) as response, tarfile.open(fileobj=response, mode="r|gz") as archive:
            for member in archive:
                entry = missing.pop(member.name, None)
                if entry is None:
                    continue
                name, digest = entry
                if not member.isfile() or not 0 <= member.size <= 1_000_000:
                    raise ValueError(f"Invalid historical archive entry: {name}")
                path = cache / digest
                with archive.extractfile(member) as stream:
                    data = stream.read()
                if sha256(data).hexdigest() != digest:
                    raise ValueError(f"Historical archive checksum mismatch: {name}")
                path.write_bytes(data)
                verified[name] = digest
                if not missing:
                    break
        if missing:
            raise ValueError(f"Historical archive is missing {len(missing)} files")

        for name, digest in verified.items():
            path = ROOT / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=path.parent) as output:
                output.write((cache / digest).read_bytes())
                output.flush()
                try:
                    os.link(output.name, path)
                except FileExistsError:
                    verify_one(ROOT, name, digest)
    return len(verified)


if __name__ == "__main__":
    print(f"Restored {restore()} historical source files.")
