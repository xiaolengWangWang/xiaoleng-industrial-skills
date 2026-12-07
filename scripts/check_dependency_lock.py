"""Reject drift between exact pins and the committed wheel lock."""
import re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read_lines(path):
    return [x.strip() for x in path.read_text(encoding="utf-8").splitlines() if x.strip() and not x.lstrip().startswith("#")]
def check():
    pins=read_lines(ROOT/"requirements-dev.txt")
    lock=read_lines(ROOT/"requirements-dev.lock")
    if len(set(pins))!=len(pins) or len(pins)!=len(lock):
        raise ValueError("dependency count or duplicate pin mismatch")
    for pin,line in zip(pins,lock):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+==[0-9][A-Za-z0-9_.+-]*",pin) or not line.startswith(pin+" "):
            raise ValueError("pin mismatch")
        hashes=line[len(pin)+1:].split()
        if not hashes or len(set(hashes))!=len(hashes) or any(not re.fullmatch(r"--hash=sha256:[0-9a-f]{64}",h) for h in hashes):
            raise ValueError("invalid hashes")
    print(f"Validated {len(pins)} frozen dependencies.")
if __name__=="__main__":check()
