"""Strict audio mux with explicit streams, duration policy and post-encode verification."""
import json
import math
import re
import subprocess
import tempfile
from pathlib import Path
from .engine_v10_1.v10_2_release_gate import probe_mp4_g05

TARGET_LUFS = -16.0
TARGET_PEAK = -1.5
MAX_SECONDS = 120.0

def _run(args, timeout):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=True)

def _probe(path, timeout):
    return json.loads(_run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)], timeout).stdout)

def _stream(info, kind):
    streams = [s for s in info["streams"] if s.get("codec_type") == kind and not s.get("disposition", {}).get("attached_pic")]
    if len(streams) != 1:
        raise ValueError(f"expected exactly one {kind} stream")
    return streams[0]

def _duration(stream, info):
    duration = float(stream.get("duration", info["format"].get("duration")))
    if not math.isfinite(duration) or not 0 < duration <= MAX_SECONDS:
        raise ValueError("invalid or excessive media duration")
    return duration

def validate_duration(video_s, audio_s, fps):
    if type(fps) is not int or fps not in (24, 30) or any(not math.isfinite(x) or not 0 < x <= MAX_SECONDS for x in (video_s, audio_s)):
        raise ValueError("invalid media timing")
    if abs(video_s-audio_s) > 1/fps + .005:
        raise ValueError("audio and video durations differ; rebuild the timeline instead of truncating")

def _measure(path, timeout, target):
    result = _run(["ffmpeg","-hide_banner","-nostats","-i",str(path),"-map","0:a:0","-af",
                   f"loudnorm=I={target}:TP={TARGET_PEAK}:LRA=7:print_format=json","-f","null","-"], timeout)
    matches = re.findall(r'\{[^{}]*"input_i"[^{}]*\}', result.stderr, re.S)
    if not matches:
        raise ValueError("missing loudness evidence")
    obj = json.loads(matches[-1])
    keys = ("input_i","input_tp","input_lra","input_thresh","target_offset")
    values = {key: float(obj[key]) for key in keys}
    if not all(math.isfinite(v) for v in values.values()):
        raise ValueError("invalid/silent loudness")
    return values

def mux_audio(video_mp4, audio_wav, out_mp4, *, fps=30, target_lufs=TARGET_LUFS, timeout_s=180):
    """Use a complete assembled narration WAV; reject mismatched timing and measure final AAC."""
    if target_lufs not in (-16.0, -14.0):
        raise ValueError("unsupported loudness profile")
    if not math.isfinite(timeout_s) or not 0 < timeout_s <= 600:
        raise ValueError("invalid timeout")
    video, voice, output = map(Path, (video_mp4,audio_wav,out_mp4))
    if not video.is_file() or not voice.is_file() or voice.suffix.lower() != ".wav":
        raise ValueError("local video and WAV required")
    if output.exists() or output.is_symlink() or output.resolve() in (video.resolve(),voice.resolve()):
        raise FileExistsError(output)
    vi, ai = _probe(video, timeout_s), _probe(voice, timeout_s)
    v, a = _stream(vi,"video"), _stream(ai,"audio")
    if not a.get("codec_name","").startswith("pcm_"):
        raise ValueError("PCM WAV required")
    vd, ad = _duration(v,vi), _duration(a,ai)
    validate_duration(vd,ad,fps)
    measured = _measure(voice,timeout_s,target_lufs)
    ch_layout = a.get("channel_layout")
    if not ch_layout:
        ch_layout = {1: "mono", 2: "stereo"}.get(a.get("channels"))
    layout_step = f",aformat=channel_layouts={ch_layout}" if ch_layout in ("mono", "stereo") else ""
    filt = (f"loudnorm=I={target_lufs}:TP={TARGET_PEAK}:LRA=7:"
            f"measured_I={measured['input_i']}:measured_TP={measured['input_tp']}:"
            f"measured_LRA={measured['input_lra']}:measured_thresh={measured['input_thresh']}:"
            f"offset={measured['target_offset']}:linear=true,aresample=48000{layout_step},apad")
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as td:
        staged = Path(td)/"mux.mp4"
        _run(["ffmpeg","-nostdin","-y","-i",str(video),"-i",str(voice),"-map",f"0:{v['index']}",
              "-map",f"1:{a['index']}","-c:v","copy","-c:a","aac","-b:a","192k","-af",filt,
              "-t",f"{vd:.6f}","-movflags","+faststart",str(staged)],timeout_s)
        gate = probe_mp4_g05(str(staged),width=v["width"],height=v["height"],fps=fps,duration_s=vd,has_audio=True,timeout_s=timeout_s)
        if gate["status"] != "PASS":
            raise ValueError(f"muxed video failed G05: {gate}")
        actual = _measure(staged,timeout_s,target_lufs)
        if abs(actual["input_i"]-target_lufs)>1 or actual["input_tp"]>-1:
            raise ValueError("final AAC loudness outside profile")
        # Hard link is atomic and does not overwrite a competing output.
        import os
        os.link(staged,output)
    return {"path":str(output),"target_lufs":target_lufs,"integrated_lufs":actual["input_i"],
            "true_peak_dbtp":actual["input_tp"],"g05":gate,"word_alignment":"NOT_RUN"}
