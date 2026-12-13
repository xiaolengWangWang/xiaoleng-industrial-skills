"""Engine V10.4.0 — Atomic-Phrase Balanced 2-Line Subtitle Wrapper & Dual-Track SRT Exporter."""
import os
import math
import re
import tempfile
from pathlib import Path
from typing import List, Tuple
from .v10_1_tts import ShotTiming

ORPHAN_PUNCT = set("，。！？、：；）】》,.!?;:")
ATOMIC_PHRASES = [
    "MQTT over TLS", "RTU over TCP", "PROFINET IRT", "PROFINET IO",
    "IEEE 754", "Node-RED", "OPC UA", "RS-485",
    "Port 102", "Port 502", "Port 4840", "Port 8883",
    "FC05/FC06", "Unit ID", "TLS 1.3",
]

def format_srt_ts(sec: float) -> str:
    if not isinstance(sec, (int, float)) or isinstance(sec, bool) or not math.isfinite(sec) or sec < 0:
        raise ValueError('invalid SRT timestamp')
    ms = int(round(sec * 1000))
    h, rem = divmod(ms, 3600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def _protected_spans(text: str) -> List[Tuple[int, int]]:
    spans = []
    for ph in ATOMIC_PHRASES:
        for m in re.finditer(re.escape(ph), text, re.IGNORECASE):
            spans.append((m.start(), m.end()))
    for m in re.finditer(r"[A-Za-z0-9_./:-]+", text):
        spans.append((m.start(), m.end()))
    return spans

def _inside_protected(pos: int, spans: List[Tuple[int, int]]) -> bool:
    return any(s < pos < e for s, e in spans)

def balance_two_lines(text: str, max_chars_per_line: int = 24) -> str:
    """Splits long subtitle into <= 2 balanced lines without breaking atomic English phrases or orphan punct."""
    if not isinstance(text, str) or type(max_chars_per_line) is not int or max_chars_per_line < 1:
        raise ValueError("invalid subtitle")
    t = " ".join(text.split())
    if not t or t[0] in ORPHAN_PUNCT:
        raise ValueError("empty subtitle or leading punctuation")
    if len(t) <= max_chars_per_line:
        return t
    spans = _protected_spans(t)
    candidates = []
    for pos in range(1, len(t)):
        if _inside_protected(pos, spans):
            continue
        left, right = t[:pos].rstrip(), t[pos:].lstrip()
        if not left or not right or right[0] in ORPHAN_PUNCT:
            continue
        if len(left) > max_chars_per_line or len(right) > max_chars_per_line:
            continue
        candidates.append((abs(len(left)-len(right)), 0 if t[pos-1] in "，。！？、：； " else 1, left, right))
    if not candidates:
        raise ValueError("subtitle cannot fit two lines without splitting protected terms; split the cue upstream")
    _, _, left, right = min(candidates)
    return left + "\n" + right

def export_dual_srt(shots: List[ShotTiming], out_dir: str, prefix: str, *, duration_s: float) -> Tuple[str, str]:
    if not isinstance(prefix, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", prefix):
        raise ValueError("invalid subtitle prefix")
    format_srt_ts(duration_s)
    if duration_s <= 0:
        raise ValueError("invalid video duration")
    root = Path(out_dir).resolve()
    disp_path = root / f"{prefix}_display.srt"
    tts_path = root / f"{prefix}_tts.srt"
    disp_blocks, tts_blocks = [], []
    idx = 1
    prev_end = 0
    for st in shots:
        for c_start, c_end, d_txt, t_txt in st.cues:
            ts = f"{format_srt_ts(c_start)} --> {format_srt_ts(c_end)}"
            start_ms, end_ms = round(c_start*1000), round(c_end*1000)
            if start_ms < prev_end or end_ms <= start_ms or c_end > duration_s:
                raise ValueError(f"invalid or overlapping SRT cue #{idx}")
            prev_end = end_ms
            disp_blocks.append(f"{idx}\n{ts}\n{balance_two_lines(d_txt)}\n")
            tts_blocks.append(f"{idx}\n{ts}\n{balance_two_lines(t_txt)}\n")
            idx += 1
    if not disp_blocks:
        raise ValueError("no subtitle cues")
    root.mkdir(parents=True, exist_ok=True)
    for path in (disp_path, tts_path):
        if path.is_symlink() or path.exists():
            raise FileExistsError(path)
    # Exclusive creation prevents overwriting an existing file or following a symlink.
    created = []
    try:
        for path, blocks in ((disp_path, disp_blocks), (tts_path, tts_blocks)):
            with path.open("x", encoding="utf-8") as f:
                created.append(path)
                f.write("\n".join(blocks))
    except Exception:
        for path in created:
            path.unlink(missing_ok=True)
        raise
    return str(disp_path), str(tts_path)
