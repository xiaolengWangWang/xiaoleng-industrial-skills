#!/usr/bin/env python3
"""Verify the archived Skill modules or restore a byte-identical V10.3.5 runtime."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

ARCHIVE = Path(__file__).resolve().parent


def verified_bytes(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA-256 mismatch: {path}")
    return data


def assemble(destination=None):
    manifest = json.loads((ARCHIVE / "manifest.json").read_text(encoding="utf-8"))
    verified = {}
    for module, files in manifest["modules"].items():
        for relative, digest in files.items():
            path = ARCHIVE / module / relative
            if not path.resolve().is_relative_to(ARCHIVE) or path.is_symlink():
                raise ValueError(f"Unsafe module path: {path}")
            verified[module, relative] = verified_bytes(path, digest)

    runtime = {}
    for relative, entry in manifest["files"].items():
        data = verified[entry["component"], entry["relative_path"]]
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise ValueError(f"Runtime SHA-256 mismatch: {relative}")
        runtime[relative] = data

    if destination is not None:
        destination = destination.parent.resolve() / destination.name
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists() or destination.is_symlink():
            raise FileExistsError(destination)
        with TemporaryDirectory(prefix=".xiaoleng-", dir=destination.parent) as temp:
            stage = Path(temp) / "runtime"
            stage.mkdir()
            for relative, data in runtime.items():
                path = stage / relative
                if not path.resolve().is_relative_to(stage):
                    raise ValueError(f"Unsafe runtime path: {relative}")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            if destination.exists() or destination.is_symlink():
                raise FileExistsError(destination)
            stage.rename(destination)
    return len(manifest["modules"]), len(verified), len(runtime)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="verify without writing a runtime")
    action.add_argument("--out", type=Path, help="restore to a new directory")
    args = parser.parse_args()
    modules, sources, files = assemble(args.out)
    print(f"Verified {modules} modules, {sources} source files and {files} runtime files.")


if __name__ == "__main__":
    main()
