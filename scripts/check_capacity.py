"""Check the expanded size of all files tracked by Git."""
import hashlib
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MB = 1_000_000


def main():
    tree = subprocess.check_output(
        ["git", "ls-tree", "-rlz", "HEAD"], cwd=ROOT
    )
    blobs = {}
    for row in tree.split(b"\0")[:-1]:
        metadata, name = row.split(b"\t", 1)
        _, kind, _, size = metadata.split()
        if kind == b"blob":
            blobs[name.decode("utf-8")] = int(size)
    total = sum(blobs.values())
    print(f"Tracked files: {len(blobs)}, {total / MB:.2f} MB")
    if total >= 80 * MB:
        print("::warning::Repository has reached 80 MB")
    if total >= 90 * MB:
        unique = {}
        for name, size in blobs.items():
            path = ROOT / name
            if path.is_symlink():
                continue
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            unique.setdefault(digest, size)
        duplicates = sum(size for name, size in blobs.items() if not (ROOT / name).is_symlink()) - sum(unique.values())
        print(f"::warning::SHA-256 scan found {duplicates / MB:.2f} MB in duplicate files")
    if total >= 99 * MB:
        raise SystemExit("Repository must stay below 99 MB")


if __name__ == "__main__":
    main()
