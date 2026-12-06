#!/usr/bin/env python3
"""
v10_engine.py — Xiaoleng Industrial Video V10.0.4 Unified Cinema-Grade Pure Cartoon Engine.
Core features (Skill V10.3.5):
  - Modular architecture: v10_protocol, v10_audio, v10_subtitle, v10_audit
  - Cross-platform CJK font discovery (XIAOLENG_FONT_PATH + Linux/macOS/Windows fallbacks)
  - Strict SRT-gap subtitle hiding + estimated token karaoke highlight + auto-wrap
  - Explicit delivery mode separation: silent_srt vs muxed_audio (--audio-dir)
  - Non-blocking FFmpeg stderr temp-file capture + isolated manifest.json packaging
  - Engineering-accurate RS485 parallel drop-tap terminals & value-derived 16-bit matrix
"""

import argparse
import json
import math
import os
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import v10_audio as audio
import v10_audit as audit
import v10_protocol as proto
import v10_shapes as shapes
import v10_subtitle as subtitle
import v10_quality as quality

SKILL_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = SKILL_ROOT / "assets"
BG_COVER_PATH = ASSETS_DIR / "cover_bg_industrial_16x9.jpg"
VERSION = (SKILL_ROOT / "VERSION.txt").read_text(encoding="utf-8").strip() if (SKILL_ROOT / "VERSION.txt").exists() else "10.3.5"
ENGINE_VERSION = (SKILL_ROOT / "ENGINE_VERSION.txt").read_text(encoding="utf-8").strip() if (SKILL_ROOT / "ENGINE_VERSION.txt").exists() else "10.0.4"

W, H, FPS = 1920, 1080, 30
COVER_SEC = audio.COVER_SEC
TRANS_SEC = 0.0  # hard cuts; never blend two subtitle-bearing frames

BG_SKY_TOP = (10, 18, 34)
BG_SKY_BOT = (22, 36, 60)
FLOOR_CLR = (15, 25, 42)
CYAN = (0, 234, 255)
AMBER = (255, 180, 20)
EMERALD = (20, 238, 148)
PURPLE = (186, 118, 255)
RED = (255, 84, 102)
WHITE = (250, 252, 255)
DARK = (10, 18, 30)
OUTLINE = (7, 12, 22)

# Re-export timing helpers for backward compatibility
count_units = audio.count_units
build_cues = audio.build_cues
write_srt = audio.write_srt

# ---------- Cross-Platform Font Discovery ----------
FONT_CANDIDATES = [
    os.environ.get("XIAOLENG_FONT_PATH", ""),
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/simhei.ttf",
]

def _discover_font():
    for cand in FONT_CANDIDATES:
        if cand and Path(cand).exists():
            for idx in range(6):
                try:
                    if "sc" in " ".join(ImageFont.truetype(cand, 24, index=idx).getname()).lower():
                        return cand, idx
                except Exception:
                    break
            return cand, 0
    raise FileNotFoundError("No CJK bold font found. Set XIAOLENG_FONT_PATH env var.")

FONT_PATH, SC_IDX = _discover_font()
_FONT_CACHE = {}

def get_font(sz):
    sz = max(12, int(sz))
    if sz not in _FONT_CACHE:
        _FONT_CACHE[sz] = ImageFont.truetype(FONT_PATH, sz, index=SC_IDX)
    return _FONT_CACHE[sz]

_MASCOT_CACHE = {}

def load_mascot(filename, target_h):
    key = (filename, int(target_h))
    if key not in _MASCOT_CACHE:
        im = Image.open(ASSETS_DIR / filename).convert("RGBA")
        bb = im.getbbox()
        if bb:
            im = im.crop(bb)
        sc = target_h / im.height
        _MASCOT_CACHE[key] = im.resize((int(im.width * sc), int(im.height * sc)), Image.Resampling.LANCZOS)
    return _MASCOT_CACHE[key]

# ---------- Primitives ----------
def lerp(a, b, p):
    return a + (b - a) * p

def ease_out_back(p):
    p = max(0.0, min(1.0, p))
    c1 = 1.70158
    return 1.0 + (c1 + 1.0) * ((p - 1.0) ** 3) + c1 * ((p - 1.0) ** 2)

def dim_color(col, factor=0.42):
    return (int(col[0] * factor), int(col[1] * factor), int(col[2] * factor))

def draw_text_center(draw, cx, cy, txt, font, fill, stroke=0):
    bb = draw.textbbox((0, 0), txt, font=font, stroke_width=stroke)
    draw.text((cx-(bb[0]+bb[2])/2, cy-(bb[1]+bb[3])/2), txt, font=font, fill=fill,
              stroke_width=stroke, stroke_fill=OUTLINE)

def fit_center(draw,cx,cy,txt,max_w,max_h,preferred,fill,minimum=24,stroke=0):
    layout.centered_text(draw,(cx-max_w/2,cy-max_h/2,cx+max_w/2,cy+max_h/2),txt,get_font,fill,preferred,minimum,stroke)

def draw_3d_text(img, pos, text, font, fill_top, depth=9):
    x, y = pos
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((x + depth + 4, y + depth + 6), text, font=font, fill=(0, 0, 0, 210))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(img)
    for k in range(depth, 0, -1):
        d.text((x + k, y + k), text, font=font, fill=(14, 34, 54, 255))
    d.text((x, y), text, font=font, fill=fill_top, stroke_width=4, stroke_fill=OUTLINE)

def build_studio_bg():
    base = Image.new("RGBA", (W, H), BG_SKY_TOP + (255,))
    draw = ImageDraw.Draw(base)
    for y in range(H):
        p = y / (H - 1)
        draw.line((0, y, W, y), fill=(
            int(lerp(BG_SKY_TOP[0], BG_SKY_BOT[0], p)),
            int(lerp(BG_SKY_TOP[1], BG_SKY_BOT[1], p)),
            int(lerp(BG_SKY_TOP[2], BG_SKY_BOT[2], p)), 255
        ))
    for x in range(0, W, 64):
        draw.line((x, 0, x, 770), fill=(26, 40, 64, 180), width=1)
    for y in range(0, 770, 64):
        draw.line((0, y, W, y), fill=(26, 40, 64, 180), width=1)
    sky_col = (16, 27, 46, 255)
    for rx, rw, rh in [(60, 120, 260), (200, 95, 190), (420, 140, 230), (620, 100, 160),
                       (1240, 130, 210), (1410, 110, 270), (1560, 150, 200), (1740, 120, 250)]:
        draw.rounded_rectangle((rx, 770 - rh, rx + rw, 770), radius=8, fill=sky_col, outline=(28, 46, 74, 255), width=2)
    shaft = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shaft)
    sd.polygon([(260, 0), (540, 0), (960, 770), (640, 770)], fill=(0, 220, 255, 16))
    sd.polygon([(1180, 0), (1440, 0), (1860, 770), (1520, 770)], fill=(255, 175, 20, 14))
    base.alpha_composite(shaft.filter(ImageFilter.GaussianBlur(36)))
    draw = ImageDraw.Draw(base)
    draw.rectangle((0, 770, W, H), fill=FLOOR_CLR + (255,))
    draw.line((0, 770, W, 770), fill=(0, 175, 210, 255), width=4)
    for dx in range(-600, 2520, 160):
        draw.line((dx, 772, 960 + (dx - 960) * 1.45, H), fill=(24, 38, 62, 255), width=2)
    draw.rectangle((0, 0, 1580, 8), fill=CYAN + (255,))
    for i in range(0, 340, 30):
        x0 = 1580 + i
        draw.polygon([(x0, 0), (x0 + 16, 0), (x0 + 6, 16), (x0 - 10, 16)], fill=AMBER + (255,))
    return base.convert("RGB")

def draw_ambient_studio_life(draw, t_global):
    for i, (rx, ry) in enumerate([(84, 560), (112, 560), (222, 620), (450, 590), (1270, 610), (1440, 550), (1770, 570)]):
        on = ((int(t_global * 3.5) + i) % 3 != 0)
        draw.ellipse((rx, ry, rx + 7, ry + 7), fill=(CYAN if i % 2 == 0 else EMERALD) if on else (28, 42, 66))
    for cx, cy, r, teeth, spd in [(145, 195, 72, 10, 0.75), (236, 260, 44, 8, -1.2), (1795, 190, 66, 10, -0.65)]:
        pts = []
        ang0 = t_global * spd
        for k in range(teeth * 2):
            a = ang0 + k * math.pi / teeth
            rad = r if k % 2 == 0 else r * 0.78
            pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
        draw.polygon(pts, fill=(24, 39, 64), outline=OUTLINE)
        draw.ellipse((cx - r * 0.35, cy - r * 0.35, cx + r * 0.35, cy + r * 0.35), fill=BG_SKY_TOP, outline=OUTLINE, width=3)
    for sk in range(8):
        sx = (140 + sk * 235 + int(t_global * 22)) % (W - 100) + 50
        sy = 130 + int(460 * ((sk * 0.41) % 1.0)) + int(16 * math.sin(t_global * 2.2 + sk))
        sr = 3 + (sk % 3)
        col = (46, 105, 148) if sk % 2 == 0 else (96, 82, 46)
        draw.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=col)

def draw_speech_bubble(draw, cx, cy, txt, fill=WHITE, txt_col=DARK, outline=CYAN, tail_dir="down", font_sz=28, pop_scale=1.0):
    if pop_scale <= 0.15:
        return
    f = get_font(max(16, int(font_sz * min(1.12, pop_scale))))
    bb = draw.textbbox((0, 0), txt, font=f)
    pw, ph = (bb[2] - bb[0]) + 42, (bb[3] - bb[1]) + 24
    x1, y1, x2, y2 = cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2
    draw.rounded_rectangle((x1 + 4, y1 + 5, x2 + 4, y2 + 5), radius=22, fill=(6, 10, 18))
    draw.rounded_rectangle((x1, y1, x2, y2), radius=22, fill=fill, outline=outline, width=4)
    if tail_dir == "down":
        draw.polygon([(cx - 12, y2 - 2), (cx + 12, y2 - 2), (cx, y2 + 18)], fill=fill)
        draw.line([(cx - 12, y2), (cx, y2 + 18), (cx + 12, y2)], fill=outline, width=4)
    draw_text_center(draw, cx, cy, txt, f, txt_col)

def draw_energy_wire(draw, x1, y1, x2, y2, col, t, active=True, width=5):
    draw.line((x1, y1, x2, y2), fill=(32, 48, 72) if not active else (46, 84, 122), width=width)
    if active:
        dist = math.hypot(x2 - x1, y2 - y1)
        if dist > 10:
            ux, uy = (x2 - x1) / dist, (y2 - y1) / dist
            d = (t * 115) % 34
            while d < dist - 14:
                draw.line((x1 + ux * d, y1 + uy * d, x1 + ux * min(dist, d + 14), y1 + uy * min(dist, d + 14)),
                          fill=col, width=max(2, width - 2))
                d += 34

def draw_glow_orb(draw, x, y, col, label=None, r=13, trail_dx=0, trail_dy=0):
    if trail_dx != 0 or trail_dy != 0:
        for k, tr in [(1, 0.58), (2, 0.34), (3, 0.18)]:
            rr = max(3, int(r * tr))
            draw.ellipse((x - trail_dx * k * 13 - rr, y - trail_dy * k * 13 - rr,
                          x - trail_dx * k * 13 + rr, y - trail_dy * k * 13 + rr), fill=col)
    draw.ellipse((x - r - 7, y - r - 7, x + r + 7, y + r + 7), outline=col, width=3)
    draw.ellipse((x - r, y - r, x + r, y + r), fill=col)
    draw.ellipse((x - 4, y - 4, x + 4, y + 4), fill=WHITE)
    if label:
        draw_speech_bubble(draw, x, y - r - 36, label, fill=(14, 28, 46), txt_col=WHITE, outline=col, tail_dir="down", font_sz=22)

def draw_impact_ripple(draw, cx, cy, col, prog):
    """Expanding interactive arrival shockwave ring (prog in 0..1)."""
    if not (0.0 < prog < 1.0):
        return
    r1 = int(14 + 46 * prog)
    r2 = int(6 + 28 * prog)
    draw.ellipse((cx - r1, cy - r1, cx + r1, cy + r1), outline=col, width=max(1, int(4 * (1 - prog))))
    draw.ellipse((cx - r2, cy - r2, cx + r2, cy + r2), outline=WHITE, width=max(1, int(3 * (1 - prog))))

def draw_grounded_mascot(frame, fn, h_px, x, y, t_global):
    if fn[:2] in ("01", "02", "03", "04") and h_px <= 440:
        h_px = max(240, h_px - 30)
    m_im = load_mascot(fn, h_px)
    bob = int(10 * math.sin(t_global * 4.2))
    if m_im.width > W-48 or m_im.height > 790:
        m_im = load_mascot(fn, max(1,int(m_im.height*min((W-48)/m_im.width,790/m_im.height))))
    x = max(24,min(int(x),W-24-m_im.width))
    y = max(90,min(int(y),860-m_im.height))-bob if y+bob<90 or y+bob+m_im.height>860 else y
    draw = ImageDraw.Draw(frame)
    cx = x + m_im.width // 2
    fy = y + m_im.height - 6
    sh_w = int(m_im.width * (0.38 - 0.03 * math.sin(t_global * 4.2)))
    draw.ellipse((cx - sh_w, fy - 12, cx + sh_w, fy + 14), fill=(7, 11, 20))
    frame.paste(m_im, (int(x), int(y + bob)), m_im)
    return bob

def draw_cartoon_device(draw, cx, cy, w, h, body_col, label, kind="plc", state="idle", t=0.0, badge_txt=None, dimmed=False, frame=None):
    return shapes.draw_cartoon_device(draw, cx, cy, w, h, body_col, label, kind=kind, state=state,
                                      t=t, badge_txt=badge_txt, dimmed=dimmed, get_font=get_font, frame=frame)

def draw_vector_lightning(draw, cx, cy, r, t):
    for k in range(4):
        ang = t * 2.5 + k * (math.pi / 2) + 0.4
        x1, y1 = cx + r * math.cos(ang), cy + r * math.sin(ang)
        x2, y2 = cx + (r + 36) * math.cos(ang + 0.12), cy + (r + 36) * math.sin(ang + 0.12)
        x3, y3 = cx + (r + 22) * math.cos(ang - 0.10), cy + (r + 22) * math.sin(ang - 0.10)
        x4, y4 = cx + (r + 62) * math.cos(ang), cy + (r + 62) * math.sin(ang)
        draw.line([(x1, y1), (x2, y2), (x3, y3), (x4, y4)], fill=AMBER, width=6)

def draw_comic_burst(draw, cx, cy, txt, r_out, r_in, spikes, t):
    pts = []
    rot = t * 4.5
    for i in range(spikes * 2):
        a = rot + i * math.pi / spikes
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    draw.polygon(pts, fill=RED, outline=AMBER)
    draw_vector_lightning(draw, cx, cy, r_out - 6, t)
    draw_text_center(draw, cx, cy, txt, get_font(32), WHITE, stroke=3)

def draw_packet_row(draw, x_start, cy, blocks, t_global):
    x = x_start
    for idx, blk in enumerate(blocks):
        label, sub, w, col = blk
        bob = int(5 * math.sin(t_global * 4.5 + idx * 0.8))
        draw.rounded_rectangle((x, cy - 62 + bob, x + w, cy + 62 + bob), radius=18,
                               fill=(16, 30, 50), outline=col, width=5)
        draw_text_center(draw, x + w / 2, cy - 16 + bob, label, get_font(30), col, stroke=2)
        draw_text_center(draw, x + w / 2, cy + 30 + bob, sub, get_font(21), WHITE)
        x += w + 14

def draw_hud(draw, series_name, ep_num, total_eps, caption, step_idx, total_steps, cue_prog, global_prog,
             kw_amber=None, kw_cyan=None, sub_visible=True, frame=None):
    draw.rounded_rectangle((46, 24, 186, 82), radius=14, fill=(14, 28, 46), outline=CYAN, width=3)
    draw.rectangle((66, 24, 166, 31), fill=AMBER)
    draw_text_center(draw, 116, 54, "小冷", get_font(34), WHITE)
    draw.text((208, 38), f"{series_name} · 第 {ep_num:02d} 集", font=get_font(26), fill=(170, 202, 232))
    draw.rounded_rectangle((1755, 28, 1874, 76), radius=12, fill=(24, 34, 52), outline=AMBER, width=2)
    draw_text_center(draw, 1814, 52, f"{ep_num:02d}/{total_eps:02d}", get_font(26), AMBER)
    for i in range(total_steps):
        bx = 1730 - (total_steps - i) * 38
        col = AMBER if i == step_idx else (CYAN if i < step_idx else (52, 72, 100))
        draw.rounded_rectangle((bx, 46, bx + (26 if i == step_idx else 14), 58), radius=5, fill=col)
    subtitle.draw_karaoke_subtitle(draw, W, caption, cue_prog, get_font, kw_amber=kw_amber, kw_cyan=kw_cyan, visible=sub_visible, frame=frame)
    draw.rectangle((0, H - 10, W, H), fill=(22, 34, 52))
    draw.rectangle((0, H - 10, int(W * global_prog), H), fill=CYAN)

def build_cover(holo_bg, ep):
    canvas = holo_bg.copy().convert("RGBA")
    veil = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(veil)
    for x in range(1380):
        vd.line((x, 0, x, H), fill=(7, 12, 22, int(205 * max(0.0, 1.0 - (x / 1380.0) ** 1.45))))
    canvas.alpha_composite(veil)
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, 1560, 10), fill=CYAN)
    for i in range(0, 380, 32):
        x0 = 1560 + i
        draw.polygon([(x0, 0), (x0 + 18, 0), (x0 + 6, 18), (x0 - 12, 18)], fill=AMBER)
    draw.rounded_rectangle((84, 72, 290, 162), radius=14, fill=(14, 28, 46, 245), outline=CYAN, width=4)
    draw.rectangle((106, 72, 268, 82), fill=AMBER)
    draw_text_center(draw, 187, 117, "小冷", get_font(52), WHITE)
    draw.rounded_rectangle((318, 82, 498, 152), radius=12, fill=(28, 22, 10, 235), outline=AMBER, width=3)
    draw_text_center(draw, 408, 117, f"第 {ep['num']:02d} 集", get_font(34), AMBER)
    m_im = load_mascot(ep["cover_mascot"], 820)
    if m_im.width > 680:
        m_im = load_mascot(ep["cover_mascot"], int(820*680/m_im.width))
    mx, my = 1565 - m_im.width // 2, 1045 - m_im.height
    safe_title_w = max(680, min(940, mx - 120))

    def _fit_cover_font(text, max_w, start_sz, min_sz=52, stroke=4):
        sz = start_sz
        while sz >= min_sz:
            f = get_font(sz)
            bb = draw.textbbox((0, 0), text, font=f, stroke_width=stroke)
            if (bb[2] - bb[0]) <= max_w:
                return f
            sz -= 4
        raise ValueError(f"Cover text exceeds safe width ({max_w}px) even at {min_sz}px: {text!r}")

    f1 = _fit_cover_font(ep["cover_l1"], safe_title_w, 128 if len(ep["cover_l1"]) <= 10 else 110)
    f2 = _fit_cover_font(ep["cover_l2"], safe_title_w, 118 if len(ep["cover_l2"]) <= 10 else 100)
    f_sub = _fit_cover_font(ep["cover_sub"], 820, 36, min_sz=22, stroke=0)
    draw_3d_text(canvas, (84, 245), ep["cover_l1"], f1, CYAN, depth=10)
    draw_3d_text(canvas, (84, 425), ep["cover_l2"], f2, WHITE, depth=10)
    draw.rounded_rectangle((84, 635, 960, 738), radius=50, fill=AMBER, outline=(255, 228, 128), width=4)
    draw_text_center(draw, 522, 686, ep["cover_sub"], f_sub, DARK)
    aura = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(aura).ellipse((mx - 40, my + 40, mx + m_im.width + 40, my + m_im.height + 20), fill=(0, 220, 255, 80))
    canvas.alpha_composite(aura.filter(ImageFilter.GaussianBlur(55)))
    canvas.alpha_composite(m_im, (mx, my))
    return canvas.convert("RGB")

def build_outro_base(holo_bg, ep, total_eps):
    canvas = holo_bg.copy().convert("RGBA")
    canvas.alpha_composite(Image.new("RGBA", (W, H), (7, 13, 24, 185)))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, 1560, 10), fill=CYAN)
    for i in range(0, 380, 32):
        x0 = 1560 + i
        draw.polygon([(x0, 0), (x0 + 18, 0), (x0 + 6, 18), (x0 - 12, 18)], fill=AMBER)
    draw_3d_text(canvas, (110, 175), "小冷", get_font(112), CYAN, depth=8)
    draw_3d_text(canvas, (110, 320), "点赞 · 收藏 · 关注不迷路", get_font(62), AMBER, depth=6)
    draw.rounded_rectangle((110, 470, 1140, 660), radius=24, fill=(14, 28, 46, 240), outline=CYAN, width=4)
    lbl = "系列完结 // 下季预告" if ep["num"] >= total_eps else f"下集预告 // {ep['num']+1:02d}/{total_eps:02d}"
    draw.text((154, 505), lbl, font=get_font(32), fill=CYAN)
    layout.centered_text(draw,(150,552,1100,634),ep["next_preview"],get_font,WHITE,40,26)
    return canvas.convert("RGB")

def blend_shutter_transition(prev_img, curr_img, p):
    p = max(0.0, min(1.0, p))
    return curr_img.copy()  # legacy API: never blend subtitle-bearing frames

# ---------- 11 Built-in Declarative Templates ----------
SCENE_REGISTRY = {}

def register_scene(name):
    def deco(fn):
        SCENE_REGISTRY[name] = fn
        return fn
    return deco

@register_scene("hub_orbit")
def _sc_hub_orbit(frame, draw, cfg, t_local, t_global, ent, ctx):
    fit_center(draw, 960, 140, cfg["title"], 1792, 76, 54, cfg.get("title_col", CYAN), minimum=32, stroke=4)
    mx = int(lerp(-280, 95, ent))
    bob = draw_grounded_mascot(frame, cfg["mascot"], 470, mx, 330, t_global)
    if cfg.get("bubble"):
        draw_speech_bubble(draw, mx + 210, 275 + bob // 2, cfg["bubble"], fill=AMBER, txt_col=DARK, outline=WHITE,
                           font_sz=28, pop_scale=ease_out_back((t_local - 0.15) / 0.30))
    hub_x, hub_y = 1135, 500
    hub_r = 108 + int(7 * math.sin(t_local * 5.0))
    draw.ellipse((hub_x - hub_r - 12, hub_y - hub_r - 12, hub_x + hub_r + 12, hub_y + hub_r + 12), outline=(0, 160, 200), width=3)
    draw.ellipse((hub_x - hub_r, hub_y - hub_r, hub_x + hub_r, hub_y + hub_r), fill=(16, 44, 68), outline=CYAN, width=6)
    focus_left = (t_local < 3.0)
    coords = [(735, 360), (735, 645), (1545, 360), (1545, 645)]
    for i, dev in enumerate(cfg["devices"][:4]):
        dx, dy = coords[i]
        lbl, kind, col, bid = dev
        lit = focus_left if i < 2 else (not focus_left)
        ang = math.atan2(hub_y - dy, hub_x - dx)
        ex, ey = hub_x - (hub_r + 18) * math.cos(ang), hub_y - (hub_r + 18) * math.sin(ang)
        sx, sy = dx + 104 * math.cos(ang), dy + 74 * math.sin(ang)
        draw_energy_wire(draw, sx, sy, ex, ey, col, t_global, active=lit, width=5)
        if lit:
            ph = (t_local * 0.95 + i * 0.25) % 1.0
            if i < 2:
                draw_glow_orb(draw, lerp(sx, ex, ph), lerp(sy, ey, ph), col, r=11, trail_dx=math.cos(ang), trail_dy=math.sin(ang))
            else:
                draw_glow_orb(draw, lerp(ex, sx, ph), lerp(ey, sy, ph), col, r=11, trail_dx=-math.cos(ang), trail_dy=-math.sin(ang))
        draw_cartoon_device(draw, dx, dy, 205, 150, col, lbl, kind=kind, state="active" if lit else "idle",
                            t=t_global + i, badge_txt=bid, dimmed=not lit)
    fit_center(draw,hub_x,hub_y-16,cfg.get("hub_title","Broker"),180,60,42,AMBER,minimum=22,stroke=2)
    fit_center(draw,hub_x,hub_y+32,cfg.get("hub_sub","Topic 路由"),180,42,24,WHITE,minimum=18)

@register_scene("three_cards")
def _sc_three_cards(frame, draw, cfg, t_local, t_global, ent, ctx):
    fit_center(draw, 960, 140, cfg["title"], 1792, 76, 52, cfg.get("title_col", AMBER), minimum=32, stroke=4)
    draw_grounded_mascot(frame, cfg["mascot"], 370, int(lerp(-220, 35, ent)), 430, t_global)
    cue_dur = max(0.5, ctx["cue"]["dur"])
    focus_i = min(2, int((t_local / cue_dur) * 3.0))
    for i, (cx, (tag, t1, l1, l2, col)) in enumerate(zip([555, 1065, 1575], cfg["cards"][:3])):
        c_ent = ease_out_back((t_local - i * 0.10) / 0.36)
        lift = -12 if i == focus_i else 0
        dy = int(lerp(90, 0, c_ent)) + lift
        if i == focus_i:
            draw.rounded_rectangle((cx - 243, 227 + dy, cx + 243, 758 + dy), radius=30, outline=col, width=3)
        draw.rounded_rectangle((cx - 235, 235 + dy, cx + 235, 750 + dy), radius=26,
                               fill=(18, 36, 58) if i == focus_i else (14, 28, 46), outline=col, width=6 if i == focus_i else 4)
        draw.rounded_rectangle((cx - 165, 260 + dy, cx + 165, 326 + dy), radius=16, fill=col)
        fit_center(draw,cx,293+dy,tag,300,55,30,DARK)
        fit_center(draw,cx,420+dy,t1,430,90,38,WHITE)
        fit_center(draw,cx,530+dy,l1,430,75,32,col)
        fit_center(draw,cx,625+dy,l2,430,75,32,WHITE)

@register_scene("four_grid")
def _sc_four_grid(frame, draw, cfg, t_local, t_global, ent, ctx):
    fit_center(draw, 960, 140, cfg["title"], 1792, 76, 52, cfg.get("title_col", CYAN), minimum=32, stroke=4)
    draw_grounded_mascot(frame, cfg["mascot"], 390, 40, 415, t_global)
    coords = [(720, 355), (1420, 355), (720, 615), (1420, 615)]
    for (cx, cy), (t1, t2, col) in zip(coords, cfg["items"][:4]):
        draw.rounded_rectangle((cx - 310, cy - 105, cx + 310, cy + 105), radius=24, fill=(14, 28, 46), outline=col, width=5)
        fit_center(draw,cx,cy-35,t1,580,76,42,col)
        fit_center(draw,cx,cy+40,t2,580,60,34,WHITE)

@register_scene("dual_compare")
def _sc_dual_compare(frame, draw, cfg, t_local, t_global, ent, ctx):
    shake = cfg.get("shake", True) and (t_local < 2.2)
    shx = int(7 * math.sin(t_global * 58)) if shake else 0
    shy = int(5 * math.cos(t_global * 64)) if shake else 0
    fit_center(draw, 960, 140, cfg["title"], 1792, 76, 52, cfg.get("title_col", CYAN), minimum=32, stroke=4)
    L, R = cfg["left"], cfg["right"]
    draw.rounded_rectangle((85 + shx, 235 + shy, 835 + shx, 755 + shy), radius=28, fill=(38, 16, 24), outline=RED, width=6)
    fit_center(draw,460+shx,300+shy,L["head"],690,70,40,RED)
    fit_center(draw,460+shx,388+shy,L["sub"],690,70,34,WHITE)
    draw_comic_burst(draw, 460 + shx, 565 + shy, L.get("burst", "报错!"), 86, 50, 10, t_global)
    draw.rounded_rectangle((1085, 235, 1835, 755), radius=28, fill=(12, 38, 30), outline=EMERALD, width=6)
    fit_center(draw,1460,300,R["head"],690,70,40,EMERALD)
    fit_center(draw,1460,388,R["sub"],690,70,34,WHITE)
    draw_cartoon_device(draw, 1460, 570, 245, 175, EMERALD, R.get("dev_label", "正常 ✓"),
                        kind=R.get("kind", "meter"), state="active", t=t_global, badge_txt=R.get("badge", "正常 ✓"))
    fn = cfg["mascot"]
    m = load_mascot(fn, 300)
    draw_grounded_mascot(frame, fn, 300, 960 - m.width // 2, 470, t_global)

@register_scene("dual_banners")
def _sc_dual_banners(frame, draw, cfg, t_local, t_global, ent, ctx):
    fit_center(draw, 960, 140, cfg["title"], 1792, 76, 52, cfg.get("title_col", AMBER), minimum=32, stroke=4)
    draw_grounded_mascot(frame, cfg["mascot"], 420, 40, 380, t_global)
    for idx, b in enumerate(cfg["banners"][:2]):
        y1, y2 = (235, 470) if idx == 0 else (520, 755)
        col = b["col"]
        bg_c = (28, 24, 14) if col == AMBER else ((38, 16, 24) if col == RED else (12, 34, 28))
        draw.rounded_rectangle((355, y1, 1835, y2), radius=24, fill=bg_c, outline=col, width=5)
        draw.rounded_rectangle((385, y1 + 40, 685, y2 - 40), radius=18, fill=col)
        fit_center(draw,535,y1+95,b["tag_top"],270,50,30,DARK)
        fit_center(draw,535,y1+145,b["tag_bot"],270,50,34,DARK)
        fit_center(draw,1255,y1+85,b["line1"],1070,70,38,WHITE)
        fit_center(draw,1255,y1+158,b["line2"],1070,70,38,col)

def packet_stage(t_local, duration):
    """Narrative stage, not a speech-aligned word timestamp."""
    progress = max(0.0, min(0.999999, t_local / max(.1, duration)))
    for i, end in enumerate((.30, .46, .83, 1.0)):
        if progress < end:
            start = (0., .30, .46, .83)[i]
            return i, (progress - start) / (end - start)


def packet_layout(draw, blocks, left=64, right=1496, gap=12):
    """Allocate by measured glyph bounds, with a legible minimum font."""
    if not blocks:
        raise ValueError("empty packet row")
    available = right-left-gap*(len(blocks)-1)
    for fs in range(45, 27, -2):
        main, sub = get_font(fs), get_font(max(20, fs-13))
        minimum = []
        for label, desc, weight, col in blocks:
            boxes = [draw.textbbox((0,0), label, font=main, stroke_width=2),
                     draw.textbbox((0,0), desc, font=sub)]
            minimum.append(max(bb[2]-bb[0] for bb in boxes)+28)
        if sum(minimum) <= available:
            spare=available-sum(minimum); total=sum(b[2] for b in blocks)
            x=left; result=[]
            for i,(m,b) in enumerate(zip(minimum,blocks)):
                w=m+int(spare*b[2]/total)
                if i==len(blocks)-1: w=right-x
                result.append((x,x+w,main,sub)); x+=w+gap
            return result
    raise ValueError("packet fields exceed available safe area; split scene")


def _draw_packet_row_large(draw, blocks, cy, focus=-1):
    for i,(blk,box) in enumerate(zip(blocks,packet_layout(draw,blocks))):
        label,desc,_,col=blk; x1,x2,main,sub=box; hot=i==focus
        draw.rounded_rectangle((x1,cy-57,x2,cy+57),radius=15,
            fill=(32,49,68) if hot else (15,28,46), outline=col,width=7 if hot else 3)
        if hot:
            draw.rounded_rectangle((x1+8,cy-49,x2-8,cy-43),radius=3,fill=col)
        draw_text_center(draw,(x1+x2)/2,cy-15,label,main,col,stroke=2)
        draw_text_center(draw,(x1+x2)/2,cy+30,desc,sub,WHITE)


def _arrow(draw, x1, x2, y, color, active, progress):
    draw.line((x1,y,x2,y),fill=color if active else (57,76,99),width=5)
    direction=1 if x2>x1 else -1
    draw.polygon([(x2,y),(x2-direction*21,y-12),(x2-direction*21,y+12)],fill=color if active else (57,76,99))
    if active:
        px=lerp(x1,x2,max(0.,min(1.,progress)))
        draw_glow_orb(draw,px,y,color,r=11,trail_dx=direction,trail_dy=0)


@register_scene("packet_blocks")
def _sc_packet_blocks(frame, draw, cfg, t_local, t_global, ent, ctx):
    fit_center(draw, 960, 140, cfg["title"], 1792, 76, 52, cfg.get("title_col", CYAN), minimum=32, stroke=4)
    rows=cfg["rows"]; comm=cfg.get("communication")
    duration=ctx["cue"]["dur"]; stage,phase=packet_stage(t_local,duration)
    m=load_mascot(cfg["mascot"],330)
    if m.width>320: m=load_mascot(cfg["mascot"],int(330*320/m.width))
    draw_grounded_mascot(frame,cfg["mascot"],m.height,1710-m.width//2,475,t_global)
    if comm:
        draw_cartoon_device(draw,220,292,290,230,CYAN,"主站网关",kind=comm["master_kind"],state="comm" if stage in (0,2,3) else "idle",t=t_global,frame=frame)
        draw_cartoon_device(draw,1305,292,290,230,EMERALD,"从站仪表 01",kind=comm["slave_kind"],state="comm" if stage in (0,1,2) else "idle",t=t_global,frame=frame)
        _arrow(draw,390,1130,243,CYAN,stage==0,phase)
        _arrow(draw,1130,390,314,EMERALD,stage==2,phase)
        draw_text_center(draw,760,213,"请求发送",get_font(30),CYAN)
        draw_text_center(draw,760,346,"响应返回",get_font(30),EMERALD)
    else:
        draw_text_center(draw,780,290,"字段逐项拆解",get_font(44),CYAN)
    for i,row in enumerate(rows):
        cy=510+i*194 if len(rows)==2 else 540
        draw_text_center(draw,780,cy-87,row["label"],get_font(28),AMBER if i==0 else EMERALD)
        focus=-1
        if i==0 and stage==0: focus=min(len(row["blocks"])-1,int(phase*len(row["blocks"])))
        elif i==0 and stage==1: focus=min(1,len(row["blocks"])-1)
        elif i==1 and stage==2: focus=min(len(row["blocks"])-1,int(phase*len(row["blocks"])))
        elif stage==3: focus=len(row["blocks"])-1
        _draw_packet_row_large(draw,row["blocks"],cy,focus)
    if len(rows)==1 and cfg.get("note"):
        draw_text_center(draw,780,710,cfg["note"],get_font(30),WHITE)
    text=("请求发送", "从站解析", "响应返回", "CRC 校验")[stage] if comm else "字段对应 · 按顺序解析"
    detail=comm["stage_notes"][stage] if comm else text
    draw.rounded_rectangle((64,799,1496,866),radius=16,fill=(13,26,43),outline=CYAN,width=2)
    draw_text_center(draw,780,833,detail,get_font(32),WHITE)

@register_scene("polling_bus")
def _sc_polling_bus(frame, draw, cfg, t_local, t_global, ent, ctx):
    fit_center(draw, 960, 140, cfg["title"], 1792, 76, 52, cfg.get("title_col", CYAN), minimum=32, stroke=4)
    draw_grounded_mascot(frame, cfg["mascot"], 440, int(lerp(-240, 60, ent)), 365, t_global)
    slaves = cfg["slaves"][:3]
    ys = [320, 525, 730] if len(slaves) == 3 else [380, 635]
    active_idx = int(t_local / 1.8) % len(slaves)
    draw_cartoon_device(draw, 620, 525, 235, 190, CYAN, cfg.get("master_label", "主站网关"), kind="plc", state="active",
                        t=t_global, badge_txt=cfg.get("master_badge", "主站"))
    if cfg.get("bubble"):
        draw_speech_bubble(draw, 620, 360, cfg["bubble"], fill=AMBER, txt_col=DARK, outline=WHITE, font_sz=26)
    for i, (lbl, kind, col, sid) in enumerate(slaves):
        sy = ys[i]
        lit = True if cfg.get("concurrent") else (i == active_idx)
        draw_energy_wire(draw, 742, 525, 1370, sy, col, t_global, active=lit, width=6)
        draw_cartoon_device(draw, 1495, sy, 235, 136, col, lbl, kind=kind, state="active" if lit else "idle",
                            t=t_global + i, badge_txt=sid, dimmed=not lit)
        if lit:
            cyc = (t_local % 1.8) / 1.8 if not cfg.get("concurrent") else ((t_local * 0.85 + i * 0.3) % 1.0)
            if cyc < 0.48:
                p_req = cyc / 0.48
                draw_glow_orb(draw, lerp(755, 1360, p_req), lerp(525, sy, p_req), AMBER, f"问 {sid}", r=11, trail_dx=1)
            elif cyc < 0.58:
                draw_impact_ripple(draw, 1370, sy, AMBER, (cyc - 0.48) / 0.10)
            else:
                p_rsp = (cyc - 0.58) / 0.42
                draw_glow_orb(draw, lerp(1360, 755, p_rsp), lerp(sy, 525, p_rsp), EMERALD, "回包 ✓", r=11, trail_dx=-1)
                if p_rsp > 0.85:
                    draw_impact_ripple(draw, 742, 525, EMERALD, (p_rsp - 0.85) / 0.15)

@register_scene("tunnel_flow")
def _sc_tunnel_flow(frame, draw, cfg, t_local, t_global, ent, ctx):
    fit_center(draw, 960, 140, cfg["title"], 1792, 76, 52, cfg.get("title_col", AMBER), minimum=32, stroke=4)
    draw_grounded_mascot(frame, cfg["mascot"], 250, 42, 600, t_global)
    L, R = cfg["left_dev"], cfg["right_dev"]
    draw_cartoon_device(draw, 280, 480, 225, 185, L[2], L[0], kind=L[1], state="active", t=t_global, badge_txt=L[3])
    draw_cartoon_device(draw, 1650, 480, 225, 185, R[2], R[0], kind=R[1], state="active", t=t_global + 1, badge_txt=R[3])
    draw.rounded_rectangle((450, 330, 1480, 640), radius=46, fill=(12, 32, 58), outline=CYAN, width=6)
    fit_center(draw,965,378,cfg.get("tunnel_label","透明传输通道"),960,60,36,CYAN)
    px = int(lerp(490, 860, (t_local * 0.45) % 1.0))
    draw_packet_row(draw, px, 505, cfg["blocks"], t_global)
    if cfg.get("footer"):
        fit_center(draw,1020,725,cfg["footer"],1500,70,36,WHITE)

@register_scene("rs485_terminator")
def _sc_rs485_terminator(frame, draw, cfg, t_local, t_global, ent, ctx):
    # Engineering-accurate parallel drop-tap RS485 bus: dual A+/B- bus below devices + vertical branch taps!
    fit_center(draw, 960, 140, cfg["title"], 1792, 76, 48, EMERALD, minimum=32, stroke=4)
    y_a, y_b = 505, 560
    draw_energy_wire(draw, 290, y_a, 1650, y_a, AMBER, t_global, active=True, width=7)
    draw_energy_wire(draw, 290, y_b, 1650, y_b, CYAN, t_global, active=True, width=7)
    draw.text((380, y_a - 34), "A+", font=get_font(24), fill=AMBER)
    draw.text((380, y_b + 8), "B-", font=get_font(24), fill=CYAN)
    # Parallel 120 ohm terminators across A+ and B- at both ends
    for rx in (290, 1650):
        draw.line((rx, y_a, rx, y_b), fill=WHITE, width=6)
        draw.rounded_rectangle((rx - 64, y_a + 2, rx + 64, y_b - 2), radius=12, fill=AMBER, outline=WHITE, width=4)
        draw_text_center(draw, rx, (y_a + y_b) / 2, "120Ω", get_font(28), DARK)
        draw_text_center(draw, rx, y_b + 28, "跨接A/B", get_font(21), EMERALD)
    # Devices placed ABOVE bus with explicit parallel branch drop taps to A+ and B-!
    nodes = [(580, CYAN, "主站", "plc", "首端"), (970, EMERALD, "01号从站", "meter", "01"), (1360, PURPLE, "02号从站", "sensor", "末端02")]
    for idx, (nx, col, lbl, kind, bid) in enumerate(nodes):
        draw.line((nx - 22, 412, nx - 22, y_a), fill=AMBER, width=5)
        draw.line((nx + 22, 412, nx + 22, y_b), fill=CYAN, width=5)
        draw.ellipse((nx - 28, y_a - 6, nx - 16, y_a + 6), fill=AMBER)
        draw.ellipse((nx + 16, y_b - 6, nx + 28, y_b + 6), fill=CYAN)
        draw_cartoon_device(draw, nx, 330, 205, 152, col, lbl, kind=kind, state="active", t=t_global + idx, badge_txt=bid)
    draw_grounded_mascot(frame, cfg["mascot"], 275, 42, 545, t_global)
    for i, rtxt in enumerate(cfg.get("rules", ["① 手拉手总线布线", "② 各设备并联接入A/B", "③ 首尾跨接 120Ω 电阻"])):
        cx = 540 + i * 510
        draw.rounded_rectangle((cx - 235, 635, cx + 235, 740), radius=20, fill=(14, 28, 46), outline=CYAN, width=4)
        fit_center(draw,cx,687,rtxt,430,80,32,WHITE)

@register_scene("bit_matrix_16")
def _sc_bit_matrix_16(frame, draw, cfg, t_local, t_global, ent, ctx):
    fit_center(draw, 960, 140, cfg["title"], 1792, 76, 50, CYAN, minimum=32, stroke=4)
    draw_grounded_mascot(frame, cfg["mascot"], 380, 40, 420, t_global)
    val = int(cfg["value"])
    active_set = set(proto.derive_active_bits(val, 16))
    bit_notes = cfg.get("bit_notes", {})
    draw.rounded_rectangle((365, 240, 1815, 425), radius=24, fill=(14, 28, 46), outline=AMBER, width=5)
    draw_text_center(draw, 1090, 302, f"十进制 {val}  =  0x{val:04X}  =  {val:016b}  |  (Val >> N) & 1", get_font(34), AMBER)
    fit_center(draw,1090,375,cfg.get("desc", "1 寄存器装 16 路状态，寄存器数据量缩至 1/16 ✓"),1380,72,34,WHITE)
    draw.rounded_rectangle((365, 485, 1815, 735), radius=24, fill=(12, 24, 40), outline=CYAN, width=4)
    for col_idx in range(16):
        bit_pos = 15 - col_idx  # MSB B15 on left -> LSB B0 on right
        is_on = bit_pos in active_set
        bx = 412 + col_idx * 86
        note_lbl, note_col = bit_notes.get(bit_pos, ("", EMERALD))
        col = note_col if is_on else (44, 64, 92)
        draw.rounded_rectangle((bx, 530, bx + 68, 610), radius=12, fill=col if is_on else (24, 36, 56), outline=col, width=3)
        draw_text_center(draw, bx + 34, 570, "1" if is_on else "0", get_font(30), DARK if is_on else WHITE)
        draw_text_center(draw, bx + 34, 648, f"B{bit_pos}", get_font(20), col if is_on else (140, 165, 195))
        if is_on and note_lbl:
            fit_center(draw,bx+34,692,note_lbl,80,32,20,col,minimum=16)

@register_scene("audible_outro")
def _sc_audible_outro(frame, draw, cfg, t_local, t_global, ent, ctx):
    for k in range(8):
        ang = t_local * 1.4 + k * (math.pi / 4)
        rr = 265 + int(22 * math.sin(t_local * 4.0 + k))
        sx, sy = 1525 + rr * math.cos(ang), 555 + rr * math.sin(ang)
        draw.ellipse((sx - 7, sy - 7, sx + 7, sy + 7), fill=AMBER if k % 2 == 0 else CYAN)
    r = 232 + int(12 * math.sin(t_local * 5.0))
    draw.ellipse((1525 - r, 555 - r, 1525 + r, 555 + r), outline=CYAN, width=3)
    draw.ellipse((1525 - r - 16, 555 - r - 16, 1525 + r + 16, 555 + r + 16), outline=AMBER, width=2)
    m_thumbs = load_mascot("mascot_04.png", 610)
    mx_t = 1525 - m_thumbs.width // 2  # stay inside safe area from first frame
    draw_grounded_mascot(frame, "mascot_04.png", 610, mx_t, 845 - m_thumbs.height, t_global)
    pp = int(5 * math.sin(t_local * 6.0))
    draw.rounded_rectangle((110 - pp, 705 - pp, 490 + pp, 785 + pp), radius=40, fill=AMBER, outline=WHITE, width=4)
    draw_text_center(draw, 300, 745, "+ 关注小冷看全集", get_font(34), DARK)

import sys
import v10_animation as animation
import v10_layout as layout
import v10_release as release
animation.register(sys.modules[__name__])

def audit_series(series_name, episodes, strict_duration=True, pacing="standard", kw_amber=None, kw_cyan=None):
    result = audit.audit_series(series_name, episodes, ASSETS_DIR, SCENE_REGISTRY,
                              font_fn=get_font, strict_duration=strict_duration,
                              pacing=pacing, kw_amber=kw_amber, kw_cyan=kw_cyan)
    d=ImageDraw.Draw(Image.new("RGB",(16,16)))
    for ep in episodes:
        try:
            layout.fit_font(d,ep['next_preview'],get_font,950,82,40,26)
        except (ValueError,KeyError,TypeError) as exc:
            raise ValueError(f"[{ep['code']}] outro layout: {exc}") from exc
        cues,_=build_cues(ep['scenes'])
        for scene,cue in zip(ep["scenes"],cues):
            if scene['mode']!='audible_outro':
                try:
                    for t in release.stage_samples(scene,cue['dur']):
                        im=Image.new('RGB',(W,H),DARK)
                        SCENE_REGISTRY[scene['mode']](im,ImageDraw.Draw(im),scene['cfg'],t,t,ease_out_back(t/.42),{'cue':cue})
                except (ValueError,KeyError,TypeError,IndexError,AttributeError) as exc:
                    raise ValueError(f"[{ep['code']}] {scene['mode']} layout: {exc}") from exc
            if scene["mode"] != "packet_blocks": continue
            cfg=scene["cfg"]
            for row in cfg["rows"]:
                packet_layout(d,row["blocks"])
            texts=[(cfg["title"],52,1800)]+[(r["label"],28,1400) for r in cfg["rows"]]
            texts += [(n,32,1390) for n in cfg.get("communication",{}).get("stage_notes",[])]
            if cfg.get("note"): texts.append((cfg["note"],30,1390))
            for text,fs,width in texts:
                bb=d.textbbox((0,0),text,font=get_font(fs),stroke_width=4)
                if bb[2]-bb[0]>width: raise ValueError(f"[{ep['code']}] packet label overflow: {text}")
    return result

def render_frame(bg, outro_base, series_name, ep, total_eps, cue, t_local, t_global, total_dur,
                 kw_amber, kw_cyan, sub_visible=True):
    mode = cue["mode"]
    ent = ease_out_back(t_local / 0.42)
    cue_prog = t_local / max(0.1, cue["dur"])
    ctx = {"series_name": series_name, "ep": ep, "total_eps": total_eps, "cue": cue}
    if mode == "audible_outro":
        frame = outro_base.copy()
        draw = ImageDraw.Draw(frame)
        SCENE_REGISTRY[mode](frame, draw, cue.get("cfg", {}), t_local, t_global, ent, ctx)
        subtitle.draw_karaoke_subtitle(draw, W, cue["caption"], cue_prog, get_font,
                                       kw_amber=kw_amber, kw_cyan=kw_cyan, visible=sub_visible, frame=frame)
        draw.rectangle((0, H - 10, W, H), fill=CYAN)
        return frame
    frame = bg.copy()
    draw = ImageDraw.Draw(frame)
    draw_ambient_studio_life(draw, t_global)
    SCENE_REGISTRY[mode](frame, draw, cue.get("cfg", {}), t_local, t_global, ent, ctx)
    draw_hud(draw, series_name, ep["num"], total_eps, cue["caption"], cue["idx"], len(ep["scenes"]),
             cue_prog, min(1.0, t_global / total_dur), kw_amber=kw_amber, kw_cyan=kw_cyan, sub_visible=sub_visible, frame=frame)
    return frame

def build_audit_sheet(cov_img, scene_frames, out_path):
    tiles = [cov_img] + scene_frames
    tw, th = 960, 540
    cols = 2
    rows = math.ceil(len(tiles) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), DARK)
    for i, im in enumerate(tiles):
        r, c = divmod(i, cols)
        sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (c * tw, r * th))
    sheet.save(out_path, quality=92)

def run_series_cli(series_name, series_slug, episodes, kw_amber=None, kw_cyan=None, total_eps=None):
    parser = argparse.ArgumentParser(description=f"Xiaoleng Engine V{ENGINE_VERSION} / Skill V{VERSION} Renderer ({series_name})")
    parser.add_argument("--out-dir", default="./out_v10", help="Isolated output directory")
    parser.add_argument("--preview-only", action="store_true", help="Fast offline audit: cover + SRT + audit_sheet.png")
    parser.add_argument("--only", default="", help="Comma-separated episode codes, e.g. MB04,MB15")
    parser.add_argument("--audio-dir", default="", help="Per-cue voiceover directory CODE/01.wav etc.; missing audio is an error")
    parser.add_argument("--pacing", default="standard", choices=["fast", "standard", "deep"], help="Duration pacing tier")
    parser.add_argument("--fps",type=int,choices=[24,30],default=30)
    parser.add_argument("--resolution",choices=["1080p","1440p","4k"],default="1440p",help="Draft output size; 1440p/4k are upscaled, not native")
    parser.add_argument("--no-zip", action="store_true", help="Skip creating final ZIP archive")
    args = parser.parse_args()

    global FPS
    FPS=args.fps
    out_w,out_h={"1080p":(1920,1080),"1440p":(2560,1440),"4k":(3840,2160)}[args.resolution]
    audit.validate_ascii_identifier(series_slug, "series_slug")
    total_eps = total_eps or len(episodes)
    audit_series(series_name, episodes, strict_duration=not bool(args.audio_dir), pacing=args.pacing, kw_amber=kw_amber, kw_cyan=kw_cyan)
    only_set = {x.strip().upper() for x in args.only.split(",") if x.strip()}
    selected = [ep for ep in episodes if (not only_set or ep["code"].upper() in only_set)]

    if not selected or only_set - {ep["code"].upper() for ep in selected}:
        raise ValueError("Unknown episode selection")
    base=Path(args.out_dir).resolve(); base.mkdir(parents=True,exist_ok=True)
    out_root=Path(tempfile.mkdtemp(prefix=f"{series_slug}_v{VERSION}_",dir=base))
    for sub in ("videos", "covers", "previews", "docs"):
        (out_root / sub).mkdir(parents=True, exist_ok=True)

    bg = build_studio_bg()
    holo_bg = Image.open(BG_COVER_PATH).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    manifest = {"engine_version": ENGINE_VERSION, "product_version": VERSION, "series": series_name, "fps":FPS,"render_canvas":[W,H],"output_resolution":[out_w,out_h],"pacing":args.pacing,"karaoke":"estimated", "native_render":(out_w,out_h)==(W,H), "publication_class":"draft_or_review_only", "transition":"hard_cut", "episodes": []}

    for ep in selected:
        t0 = time.time()
        audio_p=None; audio_qa=None
        if args.audio_dir:
            cues,total_dur,audio_p=audio.prepare_audio(args.audio_dir,ep,out_root/'videos'/f"{ep['slug']}_voice.wav")
            audio_p=audio.normalize_voice(audio_p,audio_p.with_name(audio_p.stem+"_normalized.wav"))
            audio_qa=audio.inspect_audio_quality(audio_p,expected_dur=total_dur,max_dur_diff=.002)
            if not audio_qa['ok']: raise ValueError(f"Audio QA: {audio_qa['issues']}")
        else:
            cues,total_dur=build_cues(ep['scenes'])
        prof=audit.PACING_PROFILES[args.pacing]
        if not prof['min_dur']<=total_dur<=prof['max_dur']: raise ValueError(f"Actual duration {total_dur:.3f} outside pacing profile")
        if args.audio_dir:
            for c in cues:
                if c["mode"] == "audible_outro": continue
                for t in release.stage_samples(c,c["dur"]):
                    im=Image.new("RGB",(W,H),DARK)
                    SCENE_REGISTRY[c["mode"]](im,ImageDraw.Draw(im),c["cfg"],t,t,ease_out_back(t/.42),{"cue":c})
        cov_img = build_cover(holo_bg, ep)
        cov_jpg = audit.safe_join(out_root, "covers", f"{ep['code']}_cover.jpg")
        cov_img.save(cov_jpg, quality=95)
        outro_base = build_outro_base(holo_bg, ep, total_eps)
        srt_p = audit.safe_join(out_root, "videos", f"{ep['slug']}.srt")
        write_srt(cues, srt_p)
        release.verify_srt(srt_p,cues,total_dur)

        mid_frames = []
        for c in cues:
            tl = min(2.4, c["dur"] * 0.45)
            tg = c["start"] + tl
            mid_frames.append(render_frame(bg, outro_base, series_name, ep, total_eps, c, tl, tg, total_dur,
                                           kw_amber, kw_cyan, sub_visible=True))
        sheet_p = audit.safe_join(out_root, "previews", f"{ep['code']}_audit_sheet.png")
        build_audit_sheet(cov_img, mid_frames, sheet_p)

        delivery_mode = "muxed_audio" if audio_p else "silent_srt"

        if args.preview_only:
            manifest["episodes"].append({
                "code": ep["code"], "delivery_mode": delivery_mode, "dur": total_dur,
                "release_status":"preview_only", "srt_check":"passed",
                "cover_sha256": audit.sha256_file(cov_jpg), "srt_sha256": audit.sha256_file(srt_p),
            })
            print(f"[PREVIEW {ep['code']}] {ep['title']} | {total_dur:.1f}s | mode={delivery_mode} | sheet={sheet_p.name}", flush=True)
            continue

        mp4_p = audit.safe_join(out_root, "videos", f"{ep['slug']}.mp4")
        staging_mp4=mp4_p.with_name(mp4_p.stem+".partial.mp4")
        cmd = [
            "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
            "-i", "-", "-i", str(cov_jpg),
        ]
        if audio_p:
            cmd += ["-i", str(audio_p), "-map", "0:v", "-map", "1:v", "-map", "2:a",
                    "-af", "apad", "-c:a", "aac", "-b:a", "192k", "-t", str(round(total_dur*FPS)/FPS)]
        else:
            cmd += ["-map", "0:v", "-map", "1:v"]
        if (out_w,out_h)!=(W,H): cmd += ["-filter:v:0",f"scale={out_w}:{out_h}:flags=lanczos"]
        cmd += [
            "-c:v:0", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:v:1", "mjpeg", "-disposition:v:1", "attached_pic",
            "-movflags", "+faststart", str(staging_mp4),
        ]

        # Non-blocking stderr capture via temporary file (prevents pipe buffer deadlock)
        with tempfile.TemporaryFile(mode="w+b") as err_log:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=err_log)
            cb = cov_img.tobytes()
            for _ in range(int(round(COVER_SEC * FPS))):
                proc.stdin.write(cb)

            def get_cue_and_vis(t):
                for i, c in enumerate(cues):
                    nxt = cues[i + 1]["start"] if i + 1 < len(cues) else total_dur + 1.0
                    if t < nxt:
                        return c, (c["start"] <= t < c["end"])
                return cues[-1], (cues[-1]["start"] <= t < cues[-1]["end"])

            last_fr = cov_img
            prev_ci = -1
            trans_from = cov_img
            body_frames = int(round((total_dur - COVER_SEC) * FPS))
            for fi in range(body_frames):
                tg = COVER_SEC + fi / FPS
                cue, sub_vis = get_cue_and_vis(tg)
                ci = cue["idx"]
                tl = max(0.0, tg - cue["start"])
                if ci != prev_ci:
                    trans_from = last_fr
                    prev_ci = ci
                raw_fr = render_frame(bg, outro_base, series_name, ep, total_eps, cue, tl, tg, total_dur,
                                      kw_amber, kw_cyan, sub_visible=sub_vis)
                out_fr = raw_fr  # prevent preceding subtitle leaking across cue boundaries
                last_fr = raw_fr
                proc.stdin.write(out_fr.tobytes())

            proc.stdin.close()
            rc = proc.wait()
            if rc != 0:
                err_log.seek(0)
                raise RuntimeError(err_log.read().decode(errors="ignore")[-500:])

        media=quality.verify_video(staging_mp4,out_w,out_h,FPS,total_dur,bool(audio_p))
        if audio_p:
            media["loudness"]=audio.verify_loudness(staging_mp4)
        os.replace(staging_mp4,mp4_p)
        sz_mb = mp4_p.stat().st_size / (1024 * 1024)
        manifest["episodes"].append({
            "code": ep["code"], "mp4": mp4_p.name, "srt": srt_p.name,
            "cover": cov_jpg.name, "delivery_mode": delivery_mode, "dur": total_dur,
            "mp4_sha256": audit.sha256_file(mp4_p), "srt_sha256": audit.sha256_file(srt_p),
            "cover_sha256": audit.sha256_file(cov_jpg), "audio_qa": audio_qa, "media":media,
            "release_status":"draft_upscaled" if (out_w,out_h)!=(W,H) else "pending_manual_review" if audio_p else "draft_silent",
            "srt_check":"passed",
        })
        print(f"[RENDER {ep['code']}] {ep['title']} | {total_dur:.1f}s | {sz_mb:.2f} MB | mode={delivery_mode} | {time.time()-t0:.1f}s", flush=True)

    mf_p = audit.safe_join(out_root, "docs", "manifest.json")
    audit.atomic_write_bytes(mf_p, json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))

    audit.atomic_write_bytes(out_root/'docs'/'sha256.json',json.dumps(quality.hashes(out_root),indent=2).encode())
    if not args.preview_only and not args.no_zip:
        zip_p=out_root/f"{series_slug}_v{VERSION}_pack.zip"
        tmp=zip_p.with_suffix('.tmp')
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as zf:
            for p in sorted(out_root.rglob('*')):
                if p.is_file() and p!=tmp: zf.write(p,p.relative_to(out_root).as_posix())
        with zipfile.ZipFile(tmp) as zf:
            if zf.testzip(): raise ValueError('ZIP integrity failure')
        os.replace(tmp,zip_p)
        print(f"[ZIP] {zip_p}",flush=True)
    print(f"[OUTPUT] {out_root}",flush=True)
