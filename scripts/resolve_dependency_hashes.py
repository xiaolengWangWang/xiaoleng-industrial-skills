"""Bootstrap an explicit wheel hash allowlist from public PyPI release metadata.
This is NOT an independently reviewed committed lock; review generated output before freezing.
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

def resolve(source):
    lines=[]
    for line in Path(source).read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"): continue
        match=re.fullmatch(r"([A-Za-z0-9_.-]+)==([0-9][A-Za-z0-9_.+-]*)",line)
        if not match: raise ValueError("only exact pins accepted")
        name,version=match.groups()
        with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version}/json",timeout=30) as response:
            obj=json.load(response)
        if obj["info"]["version"]!=version: raise ValueError("version mismatch")
        hashes=sorted({item["digests"]["sha256"] for item in obj["urls"] if item["packagetype"]=="bdist_wheel" and not item["yanked"]})
        if not hashes or any(not re.fullmatch("[0-9a-f]{64}",h) for h in hashes): raise ValueError("missing valid wheel hash")
        lines.append(line+" "+" ".join("--hash=sha256:"+h for h in hashes))
    if not lines: raise ValueError("empty dependency list")
    return "\n".join(lines)+"\n"

if __name__=="__main__":
    result=resolve(sys.argv[1])
    Path(sys.argv[2]).write_text(result,encoding="utf-8")
    # Expose exact generated hashes in CI logs for subsequent reviewed committed lock.
    print(result)
