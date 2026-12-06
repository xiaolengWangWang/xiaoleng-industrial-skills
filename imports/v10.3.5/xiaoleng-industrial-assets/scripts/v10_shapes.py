#!/usr/bin/env python3
"""
v10_shapes.py — V10.3.5 40-Device × 6-State High-Res 2.5D Industrial Sprite Engine (fixes A07).
- Strict 40-device canonical registry (assets/devices/registry.json) — ZERO silent fallback!
- Content-hash keyed sprite cache: (kind, sha256_12, max_w, max_h, tone)
- Public composite_layer() helper (no reliance on private draw._image when frame is passed)
- 6 full visual states with animated state/t layer:
    1. idle    (待机) : soft breathing motion + calm pedestal ring
    2. running (运行) : lively elastic bob + emerald glowing pulse ring (alias: active)
    3. comm    (通信) : cyan dual expanding RF/data ripple rings
    4. alarm   (告警) : amber warning ring + top-right yellow '!' triangle badge
    5. fault   (故障) : frantic micro-shake + red ring + top-right red '×' badge (alias: dizzy)
    6. offline (离线) : desaturated grayscale dim + grey ring + 'OFF' badge
- Independent holographic pedestal toggle (show_pedestal=True|False).
"""

import hashlib
import json
import math
from pathlib import Path
from PIL import Image, ImageEnhance

DEVICES_DIR = Path(__file__).resolve().parent.parent / "assets" / "devices"
REGISTRY_PATH = DEVICES_DIR / "registry.json"

CYAN = (0, 234, 255)
AMBER = (255, 180, 20)
EMERALD = (20, 238, 148)
PURPLE = (186, 118, 255)
RED = (255, 84, 102)
GREY = (118, 132, 152)
WHITE = (250, 252, 255)
DARK = (10, 18, 30)
OUTLINE = (7, 12, 22)

LEGACY_ALIASES = {
    "bridge": "dtu", "serial_server": "dtu",
    "meter": "pressure_gauge", "sensor": "temp_sensor",
    "cloud": "mqtt_broker", "broker": "mqtt_broker",
    "db": "tsdb", "database": "tsdb",
    "pc": "monitor", "software": "monitor", "poll": "monitor",
    "mobile": "mobile_app", "app": "mobile_app", "phone": "mobile_app",
    "screen": "hmi",
}

STATE_ALIASES = {"active": "running", "dizzy": "fault"}
VALID_STATES = ("idle", "running", "comm", "alarm", "fault", "offline")


def load_registry() -> dict:
    path = REGISTRY_PATH if REGISTRY_PATH.is_file() else REGISTRY_PATH.with_suffix(".txt")
    return json.loads(path.read_text(encoding="utf-8"))


REGISTRY = load_registry()
CANONICAL_DEVICES = {k: cn for grp in REGISTRY.values() for k, cn in grp}

_SPRITE_CACHE = {}
_ASSET_HASH_CACHE = {}


def _asset_hash(path: Path) -> str:
    st = path.stat()
    ck = (str(path), st.st_mtime_ns, st.st_size)
    if ck not in _ASSET_HASH_CACHE:
        _ASSET_HASH_CACHE[ck] = hashlib.sha256(path.read_bytes()).hexdigest()[:12]
    return _ASSET_HASH_CACHE[ck]


def composite_layer(target_img: Image.Image, layer_rgba: Image.Image, xy: tuple):
    """Public RGBA compositing helper — avoids relying on private PIL draw._image."""
    if target_img is None:
        return
    if target_img.mode == "RGBA":
        target_img.alpha_composite(layer_rgba, (int(xy[0]), int(xy[1])))
    else:
        target_img.paste(layer_rgba, (int(xy[0]), int(xy[1])), layer_rgba)


def _dim(col, f=0.42):
    return (int(col[0] * f), int(col[1] * f), int(col[2] * f))


def _text_center(draw, cx, cy, txt, font, fill):
    bb = draw.textbbox((0, 0), txt, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    draw.text((cx - tw / 2, cy - th / 2 - bb[1] * 0.5), txt, font=font, fill=fill)


def resolve_device_kind(kind: str) -> str:
    k = LEGACY_ALIASES.get(kind, kind)
    if k not in CANONICAL_DEVICES:
        raise KeyError(f"Unknown industrial device kind: {kind!r}. Must be one of 40 registered devices.")
    return k


def resolve_state(state: str) -> str:
    s = STATE_ALIASES.get(state, state)
    if s not in VALID_STATES:
        raise ValueError(f"Invalid device state: {state!r}. Valid states: {VALID_STATES}")
    return s


def _load_sprite(kind: str, max_w: int, max_h: int, tone: str = "normal"):
    p = DEVICES_DIR / f"{kind}.png"
    if not p.is_file():
        raise FileNotFoundError(f"Missing device sprite asset: {p}")
    ahash = _asset_hash(p)
    key = (kind, ahash, int(max_w), int(max_h), tone)
    if key in _SPRITE_CACHE:
        return _SPRITE_CACHE[key]
    im = Image.open(p).convert("RGBA")
    sc = min(max_w / im.width, max_h / im.height)
    nw, nh = max(16, int(im.width * sc)), max(16, int(im.height * sc))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    if tone == "dim":
        r, g, b, a = im.split()
        rgb = ImageEnhance.Brightness(Image.merge("RGB", (r, g, b))).enhance(0.46)
        im = Image.merge("RGBA", (*rgb.split(), a))
    elif tone == "offline":
        r, g, b, a = im.split()
        rgb = Image.merge("RGB", (r, g, b))
        rgb = ImageEnhance.Color(rgb).enhance(0.10)
        rgb = ImageEnhance.Brightness(rgb).enhance(0.55)
        im = Image.merge("RGBA", (*rgb.split(), a))
    _SPRITE_CACHE[key] = im
    return im


def draw_cartoon_device(draw, cx, cy, w, h, body_col, label, kind="plc", state="idle",
                        t=0.0, badge_txt=None, dimmed=False, get_font=None, frame=None,
                        show_pedestal=True):
    ckind = resolve_device_kind(kind)
    cstate = resolve_state(state)

    if cstate == "offline":
        ring_col, tone = GREY, "offline"
        lbl_col = GREY
    elif cstate == "fault":
        ring_col, tone = RED, ("dim" if dimmed else "normal")
        lbl_col = _dim(WHITE, 0.55) if dimmed else WHITE
    elif cstate == "alarm":
        ring_col, tone = AMBER, ("dim" if dimmed else "normal")
        lbl_col = _dim(WHITE, 0.55) if dimmed else WHITE
    elif cstate == "comm":
        ring_col, tone = CYAN, ("dim" if dimmed else "normal")
        lbl_col = _dim(WHITE, 0.55) if dimmed else WHITE
    elif cstate == "running":
        ring_col, tone = (_dim(body_col, 0.42) if dimmed else body_col), ("dim" if dimmed else "normal")
        lbl_col = _dim(WHITE, 0.55) if dimmed else WHITE
    else:  # idle
        ring_col, tone = (_dim(body_col, 0.42) if dimmed else body_col), ("dim" if dimmed else "normal")
        lbl_col = _dim(WHITE, 0.55) if dimmed else WHITE

    bounce = int(8 * abs(math.sin(t * 7.0))) if cstate in ("running", "comm") else (
             int(5 * math.sin(t * 34.0)) if cstate == "fault" else (
             int(4 * math.sin(t * 10.0)) if cstate == "alarm" else (
             0 if cstate == "offline" else int(2 * math.sin(t * 2.5)))))
    shake_x = int(5 * math.sin(t * 42.0)) if cstate == "fault" else 0

    target_img = frame if frame is not None else getattr(draw, "_image", None)
    sprite = _load_sprite(ckind, int(w * 0.92), int(h * 0.78), tone=tone)

    ped_y = cy + h * 0.34
    ped_rx = int(w * 0.46)
    ped_ry = max(10, int(h * 0.09))

    if show_pedestal:
        draw.ellipse((cx - ped_rx - 4, ped_y - ped_ry - 2, cx + ped_rx + 4, ped_y + ped_ry + 4), fill=(7, 12, 22))
        if cstate == "comm" and not dimmed:
            for k in (0, 1):
                rp = int(6 + 18 * ((t * 1.8 + k * 0.5) % 1.0))
                draw.ellipse((cx - ped_rx - rp, ped_y - ped_ry - rp // 2, cx + ped_rx + rp, ped_y + ped_ry + rp // 2),
                             outline=CYAN, width=2)
        elif cstate in ("running", "alarm", "fault") and not dimmed:
            rp = 4 + int(4 * math.sin(t * (12.0 if cstate != "running" else 6.0)))
            draw.ellipse((cx - ped_rx - rp, ped_y - ped_ry - rp // 2, cx + ped_rx + rp, ped_y + ped_ry + rp // 2),
                         outline=ring_col, width=2)
        draw.ellipse((cx - ped_rx, ped_y - ped_ry, cx + ped_rx, ped_y + ped_ry),
                     fill=(16, 36, 58) if tone == "normal" else (14, 22, 36), outline=ring_col, width=3)

    sx = int(cx - sprite.width / 2) + shake_x
    sy = int(ped_y - sprite.height + 6 - bounce)
    composite_layer(target_img, sprite, (sx, sy))

    ix, iy = int(cx + w * 0.36) + shake_x, int(sy + 14)
    if cstate == "fault" and not dimmed:
        draw.ellipse((ix - 15, iy - 15, ix + 15, iy + 15), fill=RED, outline=WHITE, width=2)
        draw.line((ix - 6, iy - 6, ix + 6, iy + 6), fill=WHITE, width=4)
        draw.line((ix - 6, iy + 6, ix + 6, iy - 6), fill=WHITE, width=4)
    elif cstate == "alarm" and not dimmed:
        draw.polygon([(ix, iy - 17), (ix + 16, iy + 13), (ix - 16, iy + 13)], fill=AMBER, outline=OUTLINE)
        if get_font:
            _text_center(draw, ix, iy + 2, "!", get_font(20), DARK)
    elif cstate == "comm" and not dimmed:
        draw.ellipse((ix - 8, iy - 8, ix + 8, iy + 8), fill=CYAN, outline=WHITE, width=2)
        rr = 12 + int(8 * ((t * 2.4) % 1.0))
        draw.arc((ix - rr, iy - rr, ix + rr, iy + rr), 290, 70, fill=CYAN, width=3)
    elif cstate == "offline" and get_font:
        draw.rounded_rectangle((ix - 24, iy - 13, ix + 24, iy + 13), radius=7, fill=(44, 52, 66), outline=GREY, width=2)
        _text_center(draw, ix, iy, "OFF", get_font(16), WHITE)

    if get_font and label:
        f_lbl = get_font(19)
        lw = max(106, draw.textbbox((0, 0), label, font=f_lbl)[2] + 24)
        ly1, ly2 = int(ped_y + ped_ry + 4), int(ped_y + ped_ry + 34)
        draw.rounded_rectangle((cx - lw / 2, ly1, cx + lw / 2, ly2), radius=13,
                               fill=(12, 26, 44) if tone == "normal" else (12, 18, 30), outline=ring_col, width=2)
        _text_center(draw, cx, (ly1 + ly2) / 2, label, f_lbl, lbl_col)

    if badge_txt and get_font:
        f_b = get_font(18)
        bw = max(58, draw.textbbox((0, 0), badge_txt, font=f_b)[2] + 18)
        b_fill = _dim(AMBER, 0.5) if (dimmed or cstate == "offline") else AMBER
        bx = int(max(cx - w * 0.50, sx - 6))
        by = int(sy - 22)
        draw.rounded_rectangle((bx, by, bx + bw, by + 30), radius=9, fill=b_fill, outline=OUTLINE, width=3)
        _text_center(draw, bx + bw / 2, by + 15, badge_txt, f_b, DARK)
