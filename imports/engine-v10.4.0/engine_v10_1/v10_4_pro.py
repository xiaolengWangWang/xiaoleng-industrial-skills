"""Engine V10.4.0 — Bold SC/Mono Typography, Gold Keyword Highlight, Breathing Borders, Card Focus & -14 LUFS Audio Muxer."""
import glob
import math
import os
import re
import subprocess
from typing import List, Tuple
from PIL import ImageDraw, ImageFont
from .v10_2_srt_writer import balance_two_lines

DEFAULT_HIGHLIGHTS = [
    "MQTT over TLS", "RTU over TCP", "Modbus", "Telegraf", "MQTT", "EMQX",
    "Kafka", "SCADA", "VLAN", "TLS", "PLC", "502", "8883", "SQLite", "加号", "井号",
]

def load_cjk_sc_bold(size_px: int) -> ImageFont.FreeTypeFont:
    env_p = os.environ.get("XIAOLENG_FONT_PATH", "")
    candidates = ([env_p] if env_p else []) + sorted(
        glob.glob("/usr/share/fonts/opentype/noto/*Sans*CJK*Bold*.ttc")
        + glob.glob("/usr/share/fonts/opentype/noto/*Sans*CJK*.ttc")
    )
    for p in candidates:
        if not p or not os.path.exists(p):
            continue
        for idx in range(6):
            try:
                f = ImageFont.truetype(p, size_px, index=idx)
                fam, sty = f.getname()
                if "SC" in fam and "Bold" in sty:
                    return f
            except Exception:
                break
        try:
            return ImageFont.truetype(p, size_px, index=0)
        except Exception:
            pass
    return ImageFont.load_default()

def load_mono_bold(size_px: int) -> ImageFont.FreeTypeFont:
    for p in (
        "/usr/share/fonts/truetype/liberation2/LiberationMono-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    ):
        if os.path.exists(p):
            return ImageFont.truetype(p, size_px)
    return load_cjk_sc_bold(size_px)

def draw_highlighted_subtitle(
    draw: ImageDraw.ImageDraw,
    text: str,
    cx: int,
    cy: int,
    font: ImageFont.FreeTypeFont,
    keywords: List[str] = None,
    max_chars: int = 24,
    line_spacing: int = 12,
) -> List[str]:
    kws = keywords or DEFAULT_HIGHLIGHTS
    pat = re.compile("(" + "|".join(re.escape(w) for w in sorted(kws, key=len, reverse=True)) + ")")
    lines = balance_two_lines(text, max_chars_per_line=max_chars).splitlines()
    heights = [draw.textbbox((0, 0), ln, font=font)[3] - draw.textbbox((0, 0), ln, font=font)[1] for ln in lines]
    total_h = sum(heights) + line_spacing * (len(lines) - 1)
    y = cy - total_h // 2
    for ln, lh in zip(lines, heights):
        parts = [p for p in pat.split(ln) if p]
        widths = [draw.textlength(p, font=font) for p in parts]
        x = cx - sum(widths) / 2.0
        for p, w in zip(parts, widths):
            col = (245, 158, 11, 255) if p in kws else (245, 250, 255, 255)
            draw.text((x + 2, y + 2), p, font=font, fill=(0, 6, 16, 215))
            draw.text((x, y), p, font=font, fill=col)
            x += w
        y += lh + line_spacing
    return lines

def breathing_alpha(t_sec: float, pulse_hz: float, min_a: float = 0.40, max_a: float = 1.0) -> int:
    if pulse_hz <= 0:
        return int(round(max_a * 255))
    wave = 0.5 + 0.5 * math.sin(2.0 * math.pi * pulse_hz * t_sec)
    return int(round((min_a + (max_a - min_a) * wave) * 255))

def active_card_index(elapsed_s: float, shot_dur_s: float, num_cards: int) -> int:
    if num_cards <= 1 or shot_dur_s <= 0:
        return 0
    return min(num_cards - 1, max(0, int((elapsed_s / shot_dur_s) * num_cards)))

def mux_wav_audio_lufs14(video_mp4: str, audio_wav: str, out_mp4: str) -> str:
    """G10-ready audio muxer with EBU R128 -14 LUFS loudness normalization for Douyin/Bilibili."""
    cmd = [
        "ffmpeg", "-y", "-i", video_mp4, "-i", audio_wav,
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
        "-shortest", "-movflags", "+faststart", out_mp4,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Audio mux failed: {res.stderr[-300:]}")
    return out_mp4
