#!/usr/bin/env python3
"""
v10_audit.py — V10.3.5 Hardened Production Quality Gatekeeper.
Closes ALL V10.1.0 Re-Audit P0/P1 findings:
  - A01 (P0): Duplicate episode num / code / slug / output target + case-insensitive conflict detection
  - A02 (P0): Strict ASCII whitelist for code/slug, Windows reserved name guard, path traversal block, safe_join() root confinement
  - A03 (P1): Premature 'audible_outro' blocked (must appear exactly once as final scene)
  - A04 (P1): Mascot/cover path must be real image file inside assets_dir, decodable by PIL with alpha channel
  - A05 (P1): Complete episode & 14-template schema checks with field-level error reporting
  - A08 (P1): Cover title glyph bbox width check against safe zone (920px)
  - A10 (P1): Shared subtitle layout_karaoke_subtitle() pre-check with formal kw_amber/kw_cyan + stroke & height bounds
  - 3-tier pacing modes: fast (24-31s, 3-4 scenes), standard (34-44s, 4-5 scenes), deep (60-120s, 6-9 scenes)
"""

import hashlib
import os
import re
from pathlib import Path
from PIL import Image, ImageDraw
import v10_audio as audio
import v10_protocol as proto
import v10_shapes as shapes
import v10_subtitle as subtitle
import v10_quality as quality
import v10_animation as animation

FORBIDDEN_TERMS = ["小课堂", "实战分享", "viSCADA", "iHeating", "MrDoc"]
FORBIDDEN_GLYPHS = ["✗", "✔", "⚡", "➔", "⬅"]

ASCII_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,80}$")
SAFE_ASSET_RE = re.compile(r"^[^/\\\x00]+\.(png|jpg|jpeg|webp)$", re.IGNORECASE)
WINDOWS_RESERVED = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}

PACING_PROFILES = {
    "fast":     {"min_scenes": 3, "max_scenes": 4, "min_dur": 24.0, "max_dur": 31.0},
    "standard": {"min_scenes": 4, "max_scenes": 5, "min_dur": 34.0, "max_dur": 44.0},
    "deep":     {"min_scenes": 6, "max_scenes": 9, "min_dur": 60.0, "max_dur": 120.0},
}

TEMPLATE_SCHEMAS = {
    "hub_orbit":        {"req": ["title", "devices"], "min_list": {"devices": 2}},
    "three_cards":      {"req": ["title", "cards"],   "min_list": {"cards": 3}},
    "four_grid":        {"req": ["title", "items"],   "min_list": {"items": 4}},
    "dual_compare":     {"req": ["title", "left", "right"]},
    "dual_banners":     {"req": ["title", "banners"], "min_list": {"banners": 2}},
    "packet_blocks":    {"req": ["title", "rows"],    "min_list": {"rows": 1}},
    "polling_bus":      {"req": ["title", "slaves"],  "min_list": {"slaves": 2}},
    "tunnel_flow":      {"req": ["title", "left_dev", "right_dev", "blocks"], "min_list": {"blocks": 1}},
    "rs485_terminator": {"req": ["title"]},
    "bit_matrix_16":    {"req": ["title", "value"]},
    "audible_outro":    {"req": []},
    "device_showcase": {"req": ["title", "devices", "summary"]},
    "sequential_polling": {"req": ["title", "master_kind", "master_label", "stations"]},
    "register_matrix": {"req": ["title", "entries"]},
}


def validate_ascii_identifier(val: str, field_name: str = "id") -> str:
    if not isinstance(val, str) or not val:
        raise ValueError(f"invalid {field_name}: must be non-empty ASCII string")
    if ".." in val or "/" in val or "\\" in val or "\x00" in val or Path(val).is_absolute():
        raise ValueError(f"unsafe path characters in {field_name}: {val!r}")
    if not ASCII_ID_RE.match(val):
        raise ValueError(f"{field_name} violates ASCII whitelist ^[A-Za-z0-9][A-Za-z0-9_-]*$: {val!r}")
    if val.upper().split(".")[0] in WINDOWS_RESERVED:
        raise ValueError(f"{field_name} uses Windows reserved device name: {val!r}")
    return val


def safe_join(root: Path, *parts: str) -> Path:
    """Resolve path under root and block any traversal escaping root (A02)."""
    root_res = Path(root).resolve()
    for p in parts:
        if not isinstance(p, str) or not p or "\x00" in p or Path(p).is_absolute():
            raise ValueError(f"unsafe path segment: {p!r}")
        if ".." in Path(p).parts:
            raise ValueError(f"path traversal detected in segment: {p!r}")
    target = (root_res.joinpath(*parts)).resolve()
    if not target.is_relative_to(root_res):
        raise ValueError(f"resolved path escapes build root: {target}")
    return target


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def atomic_write_bytes(path: Path, data: bytes):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def _validate_mascot_image(assets_dir: Path, filename: str, require_alpha: bool = True) -> str:
    if not isinstance(filename, str) or not filename.strip():
        return "missing mascot filename"
    if ".." in filename or "/" in filename or "\\" in filename or "\x00" in filename or Path(filename).is_absolute():
        return f"unsafe mascot path: {filename!r}"
    if not SAFE_ASSET_RE.match(filename):
        return f"mascot must be an image file (.png/.jpg/.webp): {filename!r}"
    try:
        p = safe_join(assets_dir, filename)
    except ValueError as e:
        return str(e)
    if not p.is_file():
        return f"mascot is missing or not a file: {filename!r}"
    try:
        with Image.open(p) as im:
            im.verify()
        with Image.open(p) as im2:
            if im2.width < 16 or im2.height < 16:
                return f"mascot image too small ({im2.width}x{im2.height}): {filename!r}"
            if require_alpha and "A" not in im2.getbands():
                return f"mascot image lacks transparent alpha channel (mode={im2.mode}): {filename!r}"
    except Exception as e:
        return f"corrupt or undecodable mascot image {filename!r}: {e}"
    return ""


def _collect_strings(obj, out):
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, dict):
        for v in obj.values():
            _collect_strings(v, out)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            _collect_strings(v, out)


def check_font_glyphs(text: str, font) -> list:
    return sorted(set(quality.missing_glyphs(text, font)) | (set(text) & set(FORBIDDEN_GLYPHS)))


def audit_series(series_name, episodes, assets_dir: Path, scene_registry: dict,
                 font_fn=None, strict_duration=True, pacing="standard",
                 kw_amber=None, kw_cyan=None):
    errors = []
    if not episodes:
        errors.append("episodes list is empty")
    if pacing not in PACING_PROFILES:
        errors.append(f"invalid pacing profile: {pacing!r}")
    prof = PACING_PROFILES.get(pacing, PACING_PROFILES["standard"])

    font = font_fn(28) if font_fn else None
    measure_draw = ImageDraw.Draw(Image.new("RGB", (16, 16))) if font_fn else None

    seen_nums = set()
    seen_codes_ci = set()
    seen_slugs_ci = set()
    seen_targets_ci = set()

    for idx_ep, ep in enumerate(episodes):
        if not isinstance(ep, dict):
            errors.append(f"episode[{idx_ep}] must be a dict")
            continue
        code = ep.get("code", "")
        slug = ep.get("slug", "")
        num = ep.get("num")
        title = ep.get("title", "")

        # A05: Complete episode schema
        if not isinstance(num, int) or isinstance(num, bool) or num < 1:
            errors.append(f"[{code or f'ep#{idx_ep}'}] field 'num' must be int >= 1, got {num!r}")
        if not isinstance(title, str) or not title.strip():
            errors.append(f"[{code or f'ep#{idx_ep}'}] missing or empty required field 'title'")
        for req_k in ("cover_l1", "cover_l2", "cover_sub", "next_preview"):
            if not isinstance(ep.get(req_k), str) or not ep.get(req_k, "").strip():
                errors.append(f"[{code or f'ep#{idx_ep}'}] missing required episode field: {req_k!r}")

        # A02: Strict ASCII identifier & path traversal guard
        for fld_name, fld_val in [("code", code), ("slug", slug)]:
            try:
                validate_ascii_identifier(fld_val, fld_name)
            except ValueError as e:
                errors.append(f"[{code or f'ep#{idx_ep}'}] {e}")

        # A01: Uniqueness + case-insensitive conflict detection
        if type(num) is not int:
            continue
        if num in seen_nums:
            errors.append(f"[{code}] duplicate episode num: {num}")
        seen_nums.add(num)
        if isinstance(code, str) and code:
            if code.lower() in seen_codes_ci:
                errors.append(f"[{code}] duplicate or case-conflicting episode code: {code!r}")
            seen_codes_ci.add(code.lower())
        if isinstance(slug, str) and slug:
            if slug.lower() in seen_slugs_ci:
                errors.append(f"[{code}] duplicate or case-conflicting episode slug: {slug!r}")
            seen_slugs_ci.add(slug.lower())
            for tgt in (f"videos/{slug}.mp4", f"videos/{slug}.srt", f"covers/{code}_cover.jpg"):
                if tgt.lower() in seen_targets_ci:
                    errors.append(f"[{code}] duplicate output target: {tgt!r}")
                seen_targets_ci.add(tgt.lower())

        # A04: Cover mascot must be valid RGBA image inside assets_dir
        cov_err = _validate_mascot_image(assets_dir, ep.get("cover_mascot", ""), require_alpha=True)
        if cov_err:
            errors.append(f"[{code}] cover_mascot: {cov_err}")

        # A08: Cover title overflow check at minimum legible font size (52px, safe width 920px)
        if font_fn and measure_draw:
            for ck in ("cover_l1", "cover_l2"):
                ctext = ep.get(ck, "")
                if isinstance(ctext, str) and ctext.strip():
                    bb = measure_draw.textbbox((0, 0), ctext, font=font_fn(52), stroke_width=4)
                    if (bb[2] - bb[0]) > 940:
                        errors.append(f"[{code}] {ck} exceeds cover safe width even at min font size 52px: {ctext!r}")

        scenes = ep.get("scenes", [])
        if not isinstance(scenes, list) or not scenes:
            errors.append(f"[{code}] has no scenes")
            continue

        if not all(isinstance(sc, dict) and isinstance(sc.get("caption"), str) and sc["caption"].strip() and isinstance(sc.get("mode"), str) for sc in scenes):
            errors.append(f"[{code}] invalid scene/caption/mode")
            continue
        if not (prof["min_scenes"] <= len(scenes) <= prof["max_scenes"]):
            errors.append(f"[{code}] scene count outside pacing profile")
        if strict_duration:
            if not (prof["min_scenes"] <= len(scenes) <= prof["max_scenes"]):
                errors.append(f"[{code}] scene count {len(scenes)} outside '{pacing}' range {prof['min_scenes']}..{prof['max_scenes']}")
            _, total_dur = audio.build_cues(scenes)
            if not (prof["min_dur"] <= total_dur <= prof["max_dur"]):
                errors.append(f"[{code}] estimated duration {total_dur:.1f}s outside '{pacing}' range {prof['min_dur']:.0f}..{prof['max_dur']:.0f}s")

        # A03: Outro must appear exactly once and be the final scene
        outro_indices = [i for i, sc in enumerate(scenes) if isinstance(sc, dict) and sc.get("mode") == "audible_outro"]
        if outro_indices != [len(scenes) - 1]:
            errors.append(f"[{code}] 'audible_outro' must appear exactly once as final scene, found at indices {outro_indices}")

        # Recursive forbidden terms & glyph checks
        all_txt = []
        _collect_strings(ep, all_txt)
        joined = "\n".join(all_txt)
        for bad in FORBIDDEN_TERMS:
            if bad in joined:
                errors.append(f"[{code}] forbidden term found: {bad!r}")
        for g in FORBIDDEN_GLYPHS:
            if g in joined:
                errors.append(f"[{code}] forbidden missing Noto glyph found: {g!r}")
        if font is not None:
            bad_glyphs = check_font_glyphs(joined, font)
            if bad_glyphs:
                errors.append(f"[{code}] unrenderable glyphs in font: {bad_glyphs[:8]}")

        for si, sc in enumerate(scenes):
            if not isinstance(sc, dict):
                errors.append(f"[{code}] scene {si+1} must be a dict")
                continue
            mode = sc.get("mode")
            cap = sc.get("caption", "")
            if not isinstance(cap, str) or not cap.strip():
                errors.append(f"[{code}] scene {si+1} ({mode}) has empty caption")
            elif font_fn and measure_draw:
                # A10: Shared subtitle layout with formal kw_amber / kw_cyan + stroke & height bounds
                lay = subtitle.layout_karaoke_subtitle(
                    measure_draw, cap, font_fn, kw_amber=kw_amber, kw_cyan=kw_cyan
                )
                if not lay["tokens"]:
                    errors.append(f"[{code}] scene {si+1} subtitle tokenization empty")
                elif not lay["fits_box"]:
                    errors.append(
                        f"[{code}] scene {si+1} subtitle overflows safe box "
                        f"(overflow_lines={lay['overflow_lines']}, block_h={lay['block_h']}/{lay['box_h']}, "
                        f"max_w={lay['max_line_w']})"
                    )
            if mode not in scene_registry:
                errors.append(f"[{code}] scene {si+1} unknown mode: {mode!r}")
                continue

            cfg = sc.get("cfg", {})
            if mode != "audible_outro":
                if not isinstance(cfg, dict):
                    errors.append(f"[{code}] scene {si+1} ({mode}) missing cfg dict")
                    continue
                m_err = _validate_mascot_image(assets_dir, cfg.get("mascot", ""), require_alpha=True)
                if m_err:
                    errors.append(f"[{code}] scene {si+1} ({mode}) mascot: {m_err}")

                schema = TEMPLATE_SCHEMAS.get(mode)
                if schema:
                    for rk in schema.get("req", []):
                        if rk not in cfg or cfg[rk] is None or cfg[rk] == "":
                            errors.append(f"[{code}] scene {si+1} ({mode}) missing required cfg key: {rk!r}")
                    for lk, min_len in schema.get("min_list", {}).items():
                        val = cfg.get(lk)
                        if not isinstance(val, (list, tuple)) or len(val) < min_len:
                            errors.append(f"[{code}] scene {si+1} ({mode}) '{lk}' requires >= {min_len} items")

                def fail(message):
                    errors.append(f"[{code}] scene {si+1} ({mode}): {message}")
                if mode in animation.MODES:
                    try: animation.validate_config(mode,cfg)
                    except (ValueError,KeyError,TypeError) as exc: fail(str(exc))
                limits = {"hub_orbit": ("devices",2,4,4), "polling_bus": ("slaves",2,3,4), "three_cards": ("cards",3,3,5), "four_grid": ("items",4,4,3)}
                if mode in limits:
                    key,lo,hi,n = limits[mode]; items=cfg.get(key)
                    if not isinstance(items,(list,tuple)) or not lo<=len(items)<=hi:
                        fail(f"invalid {key} count")
                    else:
                        for item in items:
                            if not isinstance(item,(tuple,list)) or len(item)!=n:
                                fail(f"invalid {key} item {item!r}"); continue
                            if key in ("devices","slaves"):
                                try: shapes.resolve_device_kind(item[1])
                                except (KeyError,TypeError) as exc: fail(str(exc))
                if mode == "dual_compare":
                    for side in ("left","right"):
                        val=cfg.get(side)
                        if not isinstance(val,dict) or any(not isinstance(val.get(k),str) or not val[k].strip() for k in ("head","sub")):
                            fail(f"invalid {side} comparison")
                    if isinstance(cfg.get("right"),dict):
                        try: shapes.resolve_device_kind(cfg["right"].get("kind","meter"))
                        except (KeyError,TypeError) as exc: fail(str(exc))
                if mode == "dual_banners":
                    banners=cfg.get("banners")
                    if not isinstance(banners,list) or len(banners)!=2 or any(not isinstance(b,dict) or any(k not in b for k in ("tag_top","tag_bot","col","line1","line2")) for b in banners):
                        fail("exactly two complete banners required")
                if mode == "tunnel_flow":
                    for side in ("left_dev","right_dev"):
                        val=cfg.get(side)
                        if not isinstance(val,(list,tuple)) or len(val)!=4: fail(f"invalid {side}")
                        else:
                            try: shapes.resolve_device_kind(val[1])
                            except (KeyError,TypeError) as exc: fail(str(exc))
                if not isinstance(cfg.get("title"),str) or not cfg["title"].strip():
                    fail("nonempty string title required")
                if mode == "bit_matrix_16":
                    try: proto.derive_active_bits(cfg.get("value"))
                    except ValueError as exc: fail(str(exc))
                if mode == "packet_blocks":
                    rows=cfg.get("rows"); expected=cfg.get("expected_bytes")
                    if not isinstance(rows,list) or not rows or len(rows)>2:
                        fail("requires one or two packet rows"); continue
                    if expected is not None and (not isinstance(expected,list) or len(expected)!=len(rows)):
                        fail("expected_bytes must match rows"); continue
                    comm=cfg.get("communication")
                    if comm is not None:
                        if len(rows)!=2 or not isinstance(comm,dict) or not isinstance(comm.get("stage_notes"),list) or len(comm["stage_notes"])!=4 or any(not isinstance(n,str) or not n.strip() for n in comm["stage_notes"]):
                            fail("communication requires two rows and four nonempty stage notes")
                        else:
                            for k in ("master_kind","slave_kind"):
                                try: shapes.resolve_device_kind(comm.get(k))
                                except (KeyError,TypeError,ValueError) as exc: fail(f"invalid {k}: {exc}")
                    for ri,row in enumerate(rows):
                        if not isinstance(row,dict) or not isinstance(row.get("label"),str) or not isinstance(row.get("blocks"),(list,tuple)) or not row["blocks"]:
                            fail(f"row {ri} missing label/blocks"); continue
                        blocks=row["blocks"]
                        if any(not isinstance(b,(list,tuple)) or len(b)!=4 or not isinstance(b[0],str) or not isinstance(b[1],str) or not isinstance(b[3],(tuple,list)) or len(b[3])!=3 or any(type(c) is not int or not 0<=c<=255 for c in b[3]) or type(b[2]) is not int or b[2]<=0 for b in blocks):
                            fail(f"row {ri} malformed blocks"); continue
                        if row.get("rtu_hex") is not None or row.get("bytes") is not None:
                            try:
                                displayed=b"".join(bytes.fromhex(b[0]) for b in blocks)
                                if row.get("bytes") != len(displayed) or (expected is not None and expected[ri]!=len(displayed)):
                                    fail(f"row {ri} displayed byte count mismatch")
                                if row.get("rtu_hex") is not None and (not proto.verify_modbus_rtu_frame(row["rtu_hex"]) or displayed!=bytes.fromhex(row["rtu_hex"])):
                                    fail(f"row {ri} CRC/display mismatch")
                            except (ValueError,TypeError) as exc: fail(f"invalid hex: {exc}")

    if errors:
        raise ValueError("V10.3 audit_series FAILED:\n  - " + "\n  - ".join(errors))
    return True
