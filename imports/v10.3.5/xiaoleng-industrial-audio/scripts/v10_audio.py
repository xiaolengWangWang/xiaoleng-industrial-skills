#!/usr/bin/env python3
"""
v10_audio.py — V10.3.5 Timing Estimator, Real Audio Calibration & Audio QA Gatekeeper (fixes A11).
Strictly distinguishes:
  - 'silent_srt'  : Jianying TTS draft mode (silent MP4 + calibrated .srt)
  - 'muxed_audio' : Finished audio video mode (real voiceover audio muxed via FFmpeg)
Includes PCM waveform QA:
  - Full-silence detection (RMS < -65 dBFS)
  - Clipping detection (peak >= -0.1 dBFS or clipped ratio > 0.1%)
  - Abnormal loudness detection (RMS outside [-35, -6] dBFS)
  - Duration consistency check against expected script timeline
"""

import json
import math
import re
import struct
import subprocess
import wave
from pathlib import Path

COVER_SEC = 0.90


def count_units(text: str) -> float:
    return (
        len(re.findall(r"[\u4e00-\u9fff]", text)) * 1.0
        + len(re.findall(r"[，。！？、：；“”‘’（）《》～…—]", text)) * 0.55
        + len(re.findall(r"[A-Z0-9]", text)) * 0.85
        + len(re.findall(r"[a-z]", text)) * 0.35
        + text.count("%") * 1.8
    )


def probe_audio_duration(audio_path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", str(audio_path)]
    )
    return float(json.loads(out)["format"]["duration"])


def _read_pcm_s16le(audio_path: Path):
    """Read mono s16le PCM samples; uses native wave for .wav, falls back to ffmpeg decode."""
    p = Path(audio_path)
    if not p.is_file():
        raise FileNotFoundError(f"Audio file not found: {p}")
    if p.suffix.lower() == ".wav":
        try:
            with wave.open(str(p), "rb") as wf:
                if wf.getsampwidth() == 2:
                    sr = wf.getframerate()
                    nch = wf.getnchannels()
                    raw = wf.readframes(wf.getnframes())
                    if raw:
                        samples = struct.unpack(f"<{len(raw)//2}h", raw)
                        dur = wf.getnframes() / float(sr) if sr > 0 else 0.0
                        return samples, sr, dur
        except Exception:
            pass
    raw = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
    )
    samples = struct.unpack(f"<{len(raw)//2}h", raw) if raw else ()
    dur = len(samples) / 16000.0
    return samples, 16000, dur


def inspect_audio_quality(audio_path: Path, expected_dur: float = None, max_dur_diff: float = 3.0) -> dict:
    """
    Analyze real voiceover PCM for silence, clipping, abnormal loudness, and duration mismatch.
    Returns dict with ok, issues, duration_sec, rms_dbfs, peak_dbfs, clipped_ratio.
    """
    samples, sr, dur = _read_pcm_s16le(Path(audio_path))
    issues = []
    if not samples or dur <= 0.05:
        return {
            "ok": False, "issues": ["empty or zero-length PCM audio"],
            "duration_sec": 0.0, "rms_dbfs": -120.0, "peak_dbfs": -120.0, "clipped_ratio": 0.0,
        }

    sum_sq = 0.0
    peak_abs = 0
    clipped = 0
    for s in samples:
        a = abs(s)
        if a > peak_abs:
            peak_abs = a
        if a >= 32760:
            clipped += 1
        sum_sq += s * s

    n = len(samples)
    rms = math.sqrt(sum_sq / n) / 32768.0
    peak = peak_abs / 32768.0
    rms_dbfs = round(20.0 * math.log10(max(rms, 1e-6)), 2)
    peak_dbfs = round(20.0 * math.log10(max(peak, 1e-6)), 2)
    clipped_ratio = round(clipped / n, 6)

    if rms_dbfs < -65.0 or peak_abs < 32:
        issues.append(f"audio is effectively silent (rms={rms_dbfs} dBFS, peak={peak_dbfs} dBFS)")
    else:
        if rms_dbfs < -35.0:
            issues.append(f"audio loudness too low (rms={rms_dbfs} dBFS < -35 dBFS)")
        elif rms_dbfs > -6.0:
            issues.append(f"audio loudness abnormally high (rms={rms_dbfs} dBFS > -6 dBFS)")
    if peak_dbfs >= -0.1 or clipped_ratio > 0.001:
        issues.append(f"audio clipping detected (peak={peak_dbfs} dBFS, clipped_ratio={clipped_ratio})")
    if expected_dur is not None and abs(dur - expected_dur) > max_dur_diff:
        issues.append(f"audio duration {dur:.2f}s mismatches expected {expected_dur:.2f}s (diff > {max_dur_diff:.1f}s)")

    return {
        "ok": len(issues) == 0,
        "issues": issues,
        "duration_sec": round(dur, 3),
        "rms_dbfs": rms_dbfs,
        "peak_dbfs": peak_dbfs,
        "clipped_ratio": clipped_ratio,
    }


def build_cues(scenes, audio_durations=None):
    """
    Build cue timeline.
    - Draft mode (audio_durations=None): calibrated Jianying 「野原小新」 estimator.
    - Calibrated mode (audio_durations=[d0, d1, ...]): exact per-cue real audio durations.
    """
    if audio_durations is not None and (len(audio_durations) != len(scenes) or any(not math.isfinite(d) or d <= 0 for d in audio_durations)):
        raise ValueError("audio durations must cover every scene and be positive")
    gap = 0.25
    if not scenes:
        raise ValueError("at least one scene required")
    t = COVER_SEC + 0.10
    out = []
    for i, sc in enumerate(scenes):
        if audio_durations is not None:
            dur = float(audio_durations[i])
        else:
            u = count_units(sc["caption"])
            dur = max(4.2, round(u / 3.90 + 0.50, 2))
        st, ed = (t,t+dur) if audio_durations is not None else (round(t,2),round(t+dur,2))
        out.append({**sc, "idx": i, "start": st, "end": ed, "dur": dur})
        t = ed + gap
    total_dur = out[-1]["end"] + 0.50 if audio_durations is not None else round(out[-1]["end"] + 0.50, 2)
    return out, total_dur


def fmt_ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(cues, path):
    blocks = [f"{i}\n{fmt_ts(c['start'])} --> {fmt_ts(c['end'])}\n{c['caption']}" for i, c in enumerate(cues, 1)]
    Path(path).write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def find_episode_audio(audio_dir, ep_code: str, ep_slug: str):
    if not audio_dir:
        return None
    d = Path(audio_dir)
    if not d.exists():
        return None
    for stem in (ep_slug, ep_code, ep_code.lower()):
        for ext in (".wav", ".mp3", ".m4a", ".aac"):
            cand = d / f"{stem}{ext}"
            if cand.is_file():
                return cand
    return None


def prepare_audio(audio_dir, ep, destination):
    """Per-cue WAV files CODE/01.wav...; exact durations from decoded PCM samples.
    Returns cues, duration, a padded PCM track. Never silently falls back.
    """
    import wave, math
    folder=Path(audio_dir)/ep['code']; chunks=[]; rate=48000
    for i, sc in enumerate(ep['scenes'],1):
        p=folder/f'{i:02d}.wav'
        if not p.is_file(): raise ValueError(f'Missing cue audio: {p}')
        qa=inspect_audio_quality(p)
        if not qa['ok']: raise ValueError(f'Audio QA failed {p}: {qa["issues"]}')
        data=subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-f','s16le','-ac','1','-ar',str(rate),'-'])
        if not data: raise ValueError(f'Empty audio: {p}')
        chunks.append(data)
    cues=[]; cursor=round((COVER_SEC+.10)*rate); gap=int(.25*rate); track=bytearray(cursor*2)
    for i,(sc,data) in enumerate(zip(ep['scenes'],chunks)):
        start=cursor/rate; track.extend(data); cursor+=len(data)//2; end=cursor/rate
        cues.append({**sc,'idx':i,'start':start,'end':end,'dur':end-start})
        if i<len(chunks)-1: track.extend(bytes(gap*2)); cursor+=gap
    tail=int(.50*rate); track.extend(bytes(tail*2)); cursor+=tail
    with wave.open(str(destination),'wb') as out:
        out.setnchannels(1); out.setsampwidth(2); out.setframerate(rate); out.writeframes(track)
    return cues,cursor/rate,Path(destination)


# Publication loudness policy: integrated -16 +/-1 LUFS; true peak <= -1 dBTP.
def measure_loudness(path, target=-16.0, true_peak=-1.5):
    proc=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(path),'-map','0:a:0','-af',f'loudnorm=I={target}:TP={true_peak}:LRA=7:print_format=json','-f','null','-'],check=True,capture_output=True,text=True)
    matches=re.findall(r'\{[^{}]*"input_i"[^{}]*\}',proc.stderr,re.S)
    if not matches: raise ValueError('missing FFmpeg loudness measurement')
    raw=json.loads(matches[-1]); result={k:float(raw[k]) for k in ('input_i','input_tp','input_lra','input_thresh','target_offset')}
    if not all(math.isfinite(v) for v in result.values()): raise ValueError('invalid or silent loudness measurement')
    return result


def verify_loudness(path):
    m=measure_loudness(path)
    if not -17<=m['input_i']<=-15 or m['input_tp']>-1:
        raise ValueError(f'Publication loudness failed: {m}')
    return {'integrated_lufs':m['input_i'],'true_peak_dbtp':m['input_tp'],'status':'passed'}


def normalize_voice(source,destination):
    source,destination=Path(source),Path(destination)
    if source.resolve()==destination.resolve(): raise ValueError('source and destination must differ')
    m=measure_loudness(source)
    with wave.open(str(source),'rb') as wf:
        if wf.getframerate()!=48000 or wf.getnchannels()!=1: raise ValueError('expected 48k mono assembled WAV')
        n=wf.getnframes()
    filt=(f"loudnorm=I=-16:TP=-1.5:LRA=7:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000,apad,atrim=end_sample={n}")
    tmp=destination.with_name(destination.stem+'.partial.wav')
    try:
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(source),'-af',filt,'-ac','1','-ar','48000','-c:a','pcm_s16le',str(tmp)],check=True)
        with wave.open(str(tmp),'rb') as wf:
            if wf.getnframes()!=n: raise ValueError('normalization changed audio sample count')
        verify_loudness(tmp)
        tmp.replace(destination)
        return destination
    finally:
        if tmp.exists(): tmp.unlink()
