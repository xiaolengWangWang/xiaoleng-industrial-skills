"""Engine V10.1.0 — Jianying Dual-Track SRT Compiler & Shot Timeline Auto-Synchronizer."""
import re
import math
from dataclasses import dataclass
from typing import List, Tuple

TTS_REPLACEMENTS: List[Tuple[str, str]] = [
    (r"(?i)\bModbus\b", "莫德巴斯"),
    (r"(?i)\bRS-?485\b", "R S 四八五"),
    (r"(?i)\bVLAN\b", "V兰"),
    (r"(?i)\bNode-RED\b", "诺德瑞德"),
    (r"(?i)\bTelegraf\b", "泰勒格拉夫"),
    (r"(?i)\bSCADA\b", "斯嘎达"),
    (r"(?i)\bCRC-?16\b", "C R C 十六"),
    (r"(?i)\bIEEE\s*754\b", "I 三 E 754"),
    (r"(?i)\bUnit\s*ID\b", "单元 I D"),
    (r"(?i)\bFC0?3\b", "F C 零三"),
    (r"(?i)\bFC0?5\b", "F C 零五"),
    (r"(?i)\bFC0?6\b", "F C 零六"),
    (r"(?i)\bFC15\b", "F C 十五"),
    (r"(?i)\bFC16\b", "F C 十六"),
    (r"(?<![0-9.])2\s*字节", "两字节"),
    # S7 (longer patterns first to avoid dash readouts or prefix splitting)
    (r"(?i)\bISO-on-TCP\b", "I S O on T C P"),
    (r"(?i)\bS7-?1500\b", "S 七 一五零零"),
    (r"(?i)\bS7-?1200\b", "S 七 一二零零"),
    (r"(?i)\bS7-?300\b", "S 七 三百"),
    (r"(?i)\bS7-?400\b", "S 七 四百"),
    (r"(?i)\bTPKT\b", "T P K T"),
    (r"(?i)\bCOTP\b", "C O T P"),
    (r"(?i)\bTSAP\b", "T S A P"),
    (r"(?i)\bS7\b", "S 七"),
    # OPC UA
    (r"(?i)\bOPC\s*UA\b", "O P C U A"),
    (r"(?i)\bopc\.tcp\b", "O P C 点 T C P"),
    (r"(?i)\bNodeId\b", "节点 I D"),
    # PROFINET
    (r"(?i)\bPROFINET\b", "普罗菲内特"),
    (r"(?i)\bGSDML\b", "G S D M L"),
    (r"(?i)\bGSD\b", "G S D"),
    # EtherCAT
    (r"(?i)\bEtherCAT\b", "以撒凯特"),
    (r"(?i)\bWKC\b", "W K C"),
    (r"(?i)\bESI\b", "E S I"),
    (r"(?i)\bPDO\b", "P D O"),
    (r"(?i)\bSDO\b", "S D O"),
]

_DIGIT_ZH = str.maketrans("0123456789", "零一二三四五六七八九")

def _hex_byte_to_tts(byte_str: str) -> str:
    b = byte_str.upper()
    if b.isdigit():
        return b.translate(_DIGIT_ZH)
    return " ".join(c.translate(_DIGIT_ZH) if c.isdigit() else c for c in b)

def compile_tts_text(display_text: str) -> str:
    """Converts standard engineering display text into Jianying anti-mispronunciation TTS text."""
    # Break consecutive hex byte sequences (3+ bytes like '01 10 00 00 00 02') before term
    # replacements so valid two-digit hex bytes (e.g., DB/DC) cannot split a frame sequence.
    def _repl_hex(m: re.Match) -> str:
        tokens = m.group(0).split()
        return "、".join(_hex_byte_to_tts(t) for t in tokens)

    out = re.sub(r"(?<![A-Za-z0-9_])(?:[0-9A-Fa-f]{2}[ \t]+){2,}[0-9A-Fa-f]{2}(?![A-Za-z0-9_])", _repl_hex, display_text)
    for pattern, repl in TTS_REPLACEMENTS:
        out = re.sub(pattern.replace(r"\b", r"(?<![A-Za-z0-9_])", 1).removesuffix(r"\b") + (r"(?![A-Za-z0-9_])" if pattern.endswith(r"\b") else ""), repl, out) if pattern.startswith(r"(?i)\b") else re.sub(pattern, repl, out)
    return out

def estimate_units(text: str) -> float:
    units = 0.0
    for ch in text:
        if "\u4e00" <= ch <= "\u9fff":
            units += 1.0
        elif ch == "%":
            units += 1.8
        elif ch in "，。！？、：；（）【】《》":
            units += 0.55
        elif ch.isupper() or ch.isdigit():
            units += 0.85
        elif ch.islower():
            units += 0.35
    return units

def compute_cue_duration(display_text: str, tts_text: str) -> float:
    u = max(estimate_units(display_text), estimate_units(tts_text))
    return max(4.0, round(u / 3.90 + 0.50, 2))

@dataclass
class ShotTiming:
    shot_index: int
    start_s: float
    end_s: float
    cues: List[Tuple[float, float, str, str]]  # (start, end, display, tts)

def build_synchronized_timeline(
    shot_lines: List[List[str]],
    cover_s: float = 0.50,
    first_cue_offset_s: float = 0.10,
    gap_s: float = 0.25,
    tail_s: float = 0.50,
) -> Tuple[List[ShotTiming], float]:
    """Derives shot boundaries strictly from cue timings so visuals can NEVER drift ahead of voiceover (fixes EP12)."""
    if any(not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) or v < 0
           for v in (cover_s, first_cue_offset_s, gap_s, tail_s)):
        raise ValueError("timeline parameters must be finite and nonnegative")
    if not shot_lines or any(not lines or any(not isinstance(line, str) or not line.strip() for line in lines) for lines in shot_lines):
        raise ValueError("every shot requires nonempty narration")
    if cover_s > 1.0:
        raise ValueError(f"Cover duration {cover_s}s exceeds 1.0s max (prevents EP12-style voiceover drift).")
    cursor = round(cover_s + first_cue_offset_s, 3)
    shots: List[ShotTiming] = []
    for idx, lines in enumerate(shot_lines, start=1):
        shot_start = cover_s if idx == 1 else shots[-1].end_s
        cues = []
        for line in lines:
            tts = compile_tts_text(line)
            dur = compute_cue_duration(line, tts)
            c_start = round(cursor, 3)
            c_end = round(cursor + dur, 3)
            cues.append((c_start, c_end, line, tts))
            cursor = round(c_end + gap_s, 3)
        shot_end = round(cursor - gap_s / 2.0, 3) if idx < len(shot_lines) else cues[-1][1]
        shots.append(ShotTiming(idx, shot_start, shot_end, cues))
    total_dur = round(shots[-1].cues[-1][1] + tail_s, 3)
    return shots, total_dur
