"""Engine V10.2.0 — Automated G01–G11 Release Gate CLI (SHA-256, FFprobe, Blackdetect, Weighted Score)."""
import hashlib
import json
import math
from fractions import Fraction
import os
import subprocess
from typing import Dict

WEIGHTS = {
    "technical_accuracy": 0.25,
    "cover_brand": 0.10,
    "body_visual": 0.20,
    "animation": 0.15,
    "subtitle": 0.10,
    "video_encoding": 0.10,
    "audio": 0.10,
}

def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def compute_weighted_score(scores: Dict[str, float]) -> float:
    missing = [k for k in WEIGHTS if k not in scores]
    if missing:
        raise ValueError(f"Missing score categories: {missing}")
    if set(scores) != set(WEIGHTS) or any(type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 100 for v in scores.values()):
        raise ValueError("scores must be finite numbers in [0, 100]")
    return round(sum(scores[k] * w for k, w in WEIGHTS.items()), 2)

def probe_mp4_g05(mp4_path: str, *, width: int, height: int, fps: int, duration_s: float, has_audio: bool, timeout_s: float = 180) -> dict:
    """Fail closed on invalid metadata, missing tools, decode errors and black segments."""
    if any(type(v) is not int or v <= 0 for v in (width, height, fps)) or type(has_audio) is not bool:
        raise ValueError("invalid expected media specification")
    if not math.isfinite(duration_s) or duration_s <= 0 or not math.isfinite(timeout_s) or timeout_s <= 0:
        raise ValueError("invalid duration or timeout")
    if not os.path.isfile(mp4_path):
        return {"status": "NOT_RUN", "reason": "file_not_found"}
    try:
        p = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", mp4_path],
                           capture_output=True, text=True, timeout=timeout_s)
        if p.returncode:
            return {"status": "FAIL", "reason": p.stderr[-1000:]}
        info = json.loads(p.stdout)
        videos = [s for s in info["streams"] if s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic")]
        audio = [s for s in info["streams"] if s.get("codec_type") == "audio"]
        if len(videos) != 1 or len(audio) != int(has_audio):
            return {"status": "FAIL", "reason": "stream_count"}
        v = videos[0]
        dur = float(v["duration"])
        if ("mp4" not in info["format"]["format_name"].split(",") or
            (v.get("codec_name"), v.get("pix_fmt"), v.get("width"), v.get("height")) != ("h264", "yuv420p", width, height) or
            Fraction(v["avg_frame_rate"]) != fps or not math.isfinite(dur) or abs(dur-duration_s) > 1/fps + .005):
            return {"status": "FAIL", "reason": "media_spec"}
        if audio:
            ad = float(audio[0]["duration"])
            if not math.isfinite(ad) or abs(ad-dur) > 1/fps + .01:
                return {"status": "FAIL", "reason": "audio_duration"}
        bd = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-v", "info", "-xerror", "-threads", "4", "-i", mp4_path,
                             "-map", f"0:{v['index']}", "-map", "0:a?", "-vf", "blackdetect=d=0.20:pix_th=0.10:pic_th=0.98", "-f", "null", "-"],
                            capture_output=True, text=True, timeout=timeout_s)
        blacks = [line for line in bd.stderr.splitlines() if "black_start:" in line]
        if bd.returncode or blacks:
            return {"status": "FAIL", "reason": "decode_or_black", "black_segments": len(blacks), "returncode": bd.returncode}
        return {"status": "PASS", "codec": "h264", "width": width, "height": height, "fps": fps,
                "black_segments_ge_0_20s": 0, "sha256": sha256_file(mp4_path)}
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError, ZeroDivisionError) as exc:
        return {"status": "FAIL", "reason": type(exc).__name__}
