"""Engine V10.2.0 — Automated G01–G11 Release Gate CLI (SHA-256, FFprobe, Blackdetect, Weighted Score)."""
import hashlib
import json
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
    return round(sum(float(scores[k]) * w for k, w in WEIGHTS.items()), 2)

def probe_mp4_g05(mp4_path: str) -> dict:
    """Runs FFprobe + FFmpeg blackdetect (>= 0.20s) and returns honest G05 status."""
    if not os.path.exists(mp4_path):
        return {"status": "NOT_RUN", "reason": "file_not_found"}
    p = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", mp4_path],
        capture_output=True, text=True,
    )
    if p.returncode != 0:
        return {"status": "FAIL", "reason": p.stderr.strip()}
    info = json.loads(p.stdout)
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
    bd = subprocess.run(
        ["ffmpeg", "-i", mp4_path, "-vf", "blackdetect=d=0.20:pix_th=0.10", "-an", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    blacks = [ln.strip() for ln in bd.stderr.splitlines() if "black_start:" in ln]
    codec_ok = (v.get("codec_name") == "h264")
    passed = codec_ok and len(blacks) == 0
    return {
        "status": "PASS" if passed else "FAIL",
        "codec": v.get("codec_name"),
        "pix_fmt": v.get("pix_fmt"),
        "width": v.get("width"),
        "height": v.get("height"),
        "black_segments_ge_0_20s": len(blacks),
        "sha256": sha256_file(mp4_path),
    }
