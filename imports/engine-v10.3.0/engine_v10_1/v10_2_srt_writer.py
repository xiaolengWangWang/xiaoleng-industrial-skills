"""Engine V10.2.0 — Balanced 2-line Subtitle Wrapper & Dual-Track SRT Exporter."""
import os
from typing import List, Tuple
from .v10_1_tts import ShotTiming

ORPHAN_PUNCT = set("，。！？、：；）】》,.!?;:")

def format_srt_ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, rem = divmod(ms, 3600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def balance_two_lines(text: str, max_chars_per_line: int = 24) -> str:
    """Splits long subtitle into <= 2 balanced lines with zero orphan leading punctuation."""
    t = text.strip()
    if len(t) <= max_chars_per_line:
        return t
    mid = len(t) // 2
    # Search near midpoint for a natural punctuation or space break
    best = None
    for delta in range(0, min(8, mid)):
        for cand in (mid + delta, mid - delta):
            if 1 < cand < len(t) - 1:
                if t[cand - 1] in "，。！？、：； " and t[cand] not in ORPHAN_PUNCT:
                    best = cand
                    break
        if best is not None:
            break
    if best is None:
        best = mid
        while best < len(t) - 1 and t[best] in ORPHAN_PUNCT:
            best += 1
    l1, l2 = t[:best].strip(), t[best:].strip()
    return f"{l1}\n{l2}" if l2 else l1

def export_dual_srt(shots: List[ShotTiming], out_dir: str, prefix: str) -> Tuple[str, str]:
    os.makedirs(out_dir, exist_ok=True)
    disp_path = os.path.join(out_dir, f"{prefix}_display.srt")
    tts_path = os.path.join(out_dir, f"{prefix}_tts.srt")
    disp_blocks, tts_blocks = [], []
    idx = 1
    prev_end = -1.0
    for st in shots:
        for c_start, c_end, d_txt, t_txt in st.cues:
            if c_start < prev_end:
                raise ValueError(f"Overlapping SRT cue #{idx}: {c_start} < {prev_end}")
            prev_end = c_end
            ts = f"{format_srt_ts(c_start)} --> {format_srt_ts(c_end)}"
            disp_blocks.append(f"{idx}\n{ts}\n{balance_two_lines(d_txt)}\n")
            tts_blocks.append(f"{idx}\n{ts}\n{balance_two_lines(t_txt)}\n")
            idx += 1
    with open(disp_path, "w", encoding="utf-8") as f:
        f.write("\n".join(disp_blocks))
    with open(tts_path, "w", encoding="utf-8") as f:
        f.write("\n".join(tts_blocks))
    return disp_path, tts_path
