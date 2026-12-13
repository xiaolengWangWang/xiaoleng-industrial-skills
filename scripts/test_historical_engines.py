"""Re-run immutable historical engines in isolated temporary working directories."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
IMPORTS=ROOT/"imports"
VERSIONS=("10.2.0","10.3.0","10.4.0")

def _link_or_copy(src,dst):
    try:
        dst.symlink_to(src,target_is_directory=True)
    except OSError:
        shutil.copytree(src,dst)

def run(args,cwd,extra=None):
    env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1",**(extra or {})}
    subprocess.run([sys.executable,*map(str,args)],cwd=cwd,env=env,check=True,timeout=300)

def main():
    with tempfile.TemporaryDirectory(prefix="archive-regression-") as tmp:
        work=Path(tmp)
        restored=work/"v1035"
        print("=== Historical Engine 10.0.4 ===",flush=True)
        run([IMPORTS/"v10.3.5"/"assemble-runtime.py","--out",restored],ROOT)
        run(["-m","unittest","discover","-s","tests","-v"],restored,{"PYTHONPATH":str(restored/"scripts")})
        for version in VERSIONS:
            print(f"=== Historical Engine {version} ===",flush=True)
            archive=IMPORTS/f"engine-v{version}"
            fixture=work/version
            asset_parent=fixture/"artifacts/file_generation/ttl=63d/intermediate/xiaoleng-industrial-assets-updated"
            asset_parent.mkdir(parents=True)
            _link_or_copy(IMPORTS/"v10.5.2"/"xiaoleng-industrial-assets"/"assets",asset_parent/"assets")
            run(["-m","unittest","discover","-s",archive/"tests","-v"],fixture,{"PYTHONPATH":str(archive)})
if __name__=="__main__":
    main()
