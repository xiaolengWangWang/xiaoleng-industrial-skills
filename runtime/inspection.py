"""Recheck an episode's deliverables from files, independently of its claimed gate statuses."""
import math
import re
import subprocess
import json
from pathlib import Path
from .release import digest,GATES
from .visual_verify import verify_decoded_frames,REFERENCE_FORMAT
from .contracts import validate
from .branding import assert_neutral
from .engine_v10_1.v10_1_tts import compile_tts_text
from .engine_v10_1.v10_2_release_gate import probe_mp4_g05
from .engine_v10_1.v10_2_srt_writer import balance_two_lines

REQUIRED_MANIFEST_KEYS = {
    "artifacts", "hashes", "timeline", "fps", "frames",
    "job_reference", "mode", "canvas", "visual_reference",
}

def _safe(root,name):
    if not isinstance(name,str) or Path(name).name!=name or name in (".","..") or "/" in name or "\\" in name:
        raise ValueError("invalid artifact filename")
    path=root/name
    if path.is_symlink() or not path.is_file():raise ValueError("missing/unsafe artifact")
    return path

def _load_strict_json(path,max_bytes=2*1024*1024):
    if path.is_symlink() or not path.is_file() or path.stat().st_size>max_bytes:
        raise ValueError("invalid or oversized JSON file")
    def unique(items):
        result={}
        for k,v in items:
            if k in result:raise ValueError(f"duplicate JSON key: {k}")
            result[k]=v
        return result
    return json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=unique)

def _millis(value):
    return round(value*1000)

def _stamp(value):
    match=re.fullmatch(r"(\d{2}):(\d{2}):(\d{2}),(\d{3})",value)
    if not match:raise ValueError("invalid SRT timestamp")
    h,m,s,ms=map(int,match.groups())
    if m>=60 or s>=60:raise ValueError("invalid timestamp fields")
    return ((h*60+m)*60+s)*1000+ms

def verify_srt(path,cues,key):
    if path.stat().st_size>2*1024*1024:raise ValueError("SRT too large")
    blocks=path.read_text(encoding="utf-8-sig").strip().split("\n\n")
    if len(blocks)!=len(cues):raise ValueError("SRT cue count differs")
    prev=0
    for i,(block,cue) in enumerate(zip(blocks,cues),1):
        lines=block.splitlines()
        if len(lines) not in (3,4) or lines[0]!=str(i):raise ValueError("invalid SRT block")
        times=lines[1].split(" --> ")
        if len(times)!=2:raise ValueError("invalid time arrow")
        start,end=map(_stamp,times)
        if not prev<=start<end or (start,end)!=(_millis(cue["start_s"]),_millis(cue["end_s"])):
            raise ValueError("SRT timing differs from timeline")
        if "\n".join(lines[2:])!=balance_two_lines(cue[key]):raise ValueError("SRT text differs")
        prev=end

def inspect_episode(root,manifest,*,timeout_s=180):
    root=Path(root).resolve(strict=True)
    if not isinstance(manifest,dict) or not REQUIRED_MANIFEST_KEYS.issubset(manifest):
        raise ValueError("invalid manifest: missing required fields")
    if not isinstance(manifest["artifacts"],dict) or not isinstance(manifest["job_reference"],dict) or not isinstance(manifest["visual_reference"],dict):
        raise ValueError("invalid manifest: malformed nested sections")
    paths={k:_safe(root,v) for k,v in manifest["artifacts"].items()}
    if set(paths)!={"mp4","display_srt","tts_srt"}:raise ValueError("missing delivery artifact")
    hashes={k:digest(v) for k,v in paths.items()}
    if hashes!=manifest["hashes"]:raise ValueError("artifact hash mismatch")
    if "delivery" in manifest:
        delivery = manifest["delivery"]
        required = {"subtitles", "16x9_4k", "9x16_4k", "1x1_card", "archive"}
        if not isinstance(delivery, dict) or not required.issubset(delivery):
            raise ValueError("incomplete delivery package")
        for item in delivery.values():
            if not isinstance(item, dict) or digest(_safe(root,item.get("file"))) != item.get("sha256"):
                raise ValueError("delivery hash mismatch")
        if delivery["subtitles"]["sha256"] != hashes["display_srt"]:
            raise ValueError("sidecar differs from display subtitles")
    t=manifest["timeline"]; fps=manifest["fps"]; count=manifest["frames"]
    validate("timeline",t)
    job_info=manifest["job_reference"]
    job_path=_safe(root,job_info.get("file"))
    if job_path.stat().st_size>2*1024*1024 or digest(job_path)!=job_info.get("sha256"):
        raise ValueError("job evidence hash mismatch")
    job=_load_strict_json(job_path)
    if job["timeline"]!=t or job["assets"]["mode"]!=manifest["mode"] or job["assets"]["canvas"]!={**manifest["canvas"],"fps":fps}:
        raise ValueError("job/manifest mismatch")
    if manifest["mode"]=="enterprise":
        if job["assets"]["mascot"] is not None:raise ValueError("enterprise mascot forbidden")
        assert_neutral(job["knowledge"],job["assets"]["nodes"],job["storyboard"],t["cues"])
    for cue in t["cues"]:
        if cue["end_s"]>t["duration_s"] or cue["tts"]!=compile_tts_text(cue["display"]):
            raise ValueError("cue outside duration or TTS mismatch")
    if fps not in (24,30) or type(count) is not int or not 1<=count<=3600:raise ValueError("invalid frame specification")
    if t["delivery_mode"] not in ("silent_srt","muxed_audio") or not math.isfinite(t["duration_s"]) or abs(t["duration_s"]-count/fps)>1/fps:
        raise ValueError("invalid episode timeline")
    verify_srt(paths["display_srt"],t["cues"],"display")
    verify_srt(paths["tts_srt"],t["cues"],"tts")
    raw=subprocess.run(["ffprobe","-v","error","-threads","4","-select_streams","v:0","-count_frames","-show_entries","stream=width,height,nb_read_frames","-of","json",str(paths["mp4"])],check=True,capture_output=True,text=True,timeout=timeout_s)
    streams=json.loads(raw.stdout).get("streams") or []
    if not streams:raise ValueError("missing video stream")
    stream=streams[0]
    if int(stream["nb_read_frames"])!=count:raise ValueError("decoded frame count mismatch")
    width,height=stream["width"],stream["height"]
    if (width,height) not in ((1920,1080),(2560,1440),(3840,2160)):raise ValueError("unsupported canvas")
    if manifest.get("canvas")!={"width":width,"height":height}:
        raise ValueError("decoded dimensions differ from expected canvas")
    reference_info=manifest["visual_reference"]
    if reference_info.get("format")!=REFERENCE_FORMAT:
        raise ValueError("legacy or unsupported visual reference; regenerate draft with RGB verification")
    reference=_safe(root,reference_info.get("file"))
    if digest(reference)!=reference_info.get("sha256"):
        raise ValueError("visual reference hash mismatch")
    visual=verify_decoded_frames(paths["mp4"],reference,count,timeout_s=timeout_s)
    g05=probe_mp4_g05(str(paths["mp4"]),width=width,height=height,fps=fps,duration_s=count/fps,has_audio=t["delivery_mode"]=="muxed_audio",timeout_s=timeout_s)
    gates={g:{"status":"NOT_RUN","evidence":""} for g in GATES}
    gates["G03"]={"status":"PASS","evidence":"both SRT files match bound cue times and deterministic wrapping"}
    gates["G05"]={"status":g05["status"],"evidence":json.dumps(g05,sort_keys=True)}
    gates["G06"]={"status":"NOT_RUN","evidence":"hashes verified; human score and review pending"}
    return {"hashes":hashes,"gates":gates,"delivery_mode":t["delivery_mode"],"voice_authorized":False,
            "decoded_frames":count,"mode":manifest["mode"],"job_sha256":job_info["sha256"],"visual_reference_sha256":reference_info["sha256"],"visual_evidence":visual,"release_eligible":False,"word_alignment":"NOT_RUN"}
