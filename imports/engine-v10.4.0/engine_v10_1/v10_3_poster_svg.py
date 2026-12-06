"""Engine V10.3.0 — Native 4K Knowledge Poster (16:9 / 9:16 / 1:1) & Vector SVG Schematic Engine."""
import html
import os
from typing import Dict, List
from PIL import Image, ImageDraw
from .v10_1_assets import AssetCatalogV105, STATE_SPECS
from .v10_2_renderer import _load_font, _hex_rgba

POSTER_PRESETS = {
    "16x9_4k": (3840, 2160),
    "9x16_4k": (2160, 3840),
    "1x1_card": (2160, 2160),
}

def render_4k_poster(
    assets_root: str,
    out_png: str,
    title: str,
    subtitle: str,
    scope: str,
    references: List[str],
    nodes: List[Dict],
    points: List[str],
    spec: str = "16x9_4k",
) -> dict:
    if spec not in POSTER_PRESETS:
        raise ValueError(f"Unknown poster spec: {spec}")
    W, H = POSTER_PRESETS[spec]
    cat = AssetCatalogV105(assets_root)
    bg = Image.open(os.path.join(assets_root, "cover_bg_industrial_16x9.jpg")).convert("RGBA").resize((W, H), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(bg)

    pad = 160 if W >= 3840 else 108
    f_h1 = _load_font(86)
    f_h2 = _load_font(44)
    f_card_t = _load_font(46)
    f_body = _load_font(38)
    f_meta = _load_font(32)

    # Header
    draw.text((pad, pad), title, font=f_h1, fill=(240, 248, 255, 255))
    draw.text((pad, pad + 115), subtitle, font=f_h2, fill=_hex_rgba("#06B6D4"))
    draw.line([(pad, pad + 190), (W - pad, pad + 190)], fill=_hex_rgba("#06B6D4", 150), width=4)

    # Left panel: HD 2.5D Device Topology (16:9 split)
    left_x2 = int(W * 0.56) if W >= 3840 else W - pad
    top_y = pad + 240
    bot_y = H - pad - 170
    draw.rounded_rectangle([pad, top_y, left_x2, bot_y], radius=32, fill=(9, 21, 40, 185),
                           outline=_hex_rgba("#38BDF8", 130), width=3)

    cols = 2
    cell_w = (left_x2 - pad - 120) // cols
    cell_h = (bot_y - top_y - 120) // max(1, (len(nodes) + 1) // cols)
    for idx, nd in enumerate(nodes):
        c_i, r_i = idx % cols, idx // cols
        cx = pad + 60 + c_i * cell_w + cell_w // 2
        cy = top_y + 60 + r_i * cell_h + cell_h // 2
        st = STATE_SPECS[nd.get("state", "running")]
        draw.rounded_rectangle([cx - 340, cy - 260, cx + 340, cy + 260], radius=24,
                               fill=(15, 32, 58, 225), outline=_hex_rgba(st["color"], 230), width=4)
        res = cat.resolve_device(nd["device_id"], target_px=340)
        dev_fp = os.path.join(assets_root, os.path.relpath(res["device"].file_path, "assets"))
        dev_im = Image.open(dev_fp).convert("RGBA")
        dev_im.thumbnail((res["render_px"], res["render_px"]), Image.Resampling.LANCZOS)
        bg.alpha_composite(dev_im, (cx - dev_im.width // 2, cy - 35 - dev_im.height // 2))
        draw.text((cx, cy + 200), nd["label"], font=f_body, fill=(240, 248, 255, 255), anchor="mm")

    # Right panel: Engineering Points (for 16:9)
    if W >= 3840:
        rx1 = left_x2 + 64
        draw.rounded_rectangle([rx1, top_y, W - pad, bot_y], radius=32, fill=(12, 26, 48, 200),
                               outline=_hex_rgba("#F59E0B", 160), width=3)
        draw.text((rx1 + 56, top_y + 52), "核心工程要点", font=f_card_t, fill=_hex_rgba("#F59E0B"))
        y_cur = top_y + 145
        for p_idx, pt in enumerate(points, start=1):
            draw.text((rx1 + 56, y_cur), f"{p_idx}. {pt}", font=f_body, fill=(230, 240, 250, 255))
            y_cur += 110

    # Mandatory footer: scope + references (zero truncation)
    foot_y = H - pad - 120
    draw.line([(pad, foot_y - 24), (W - pad, foot_y - 24)], fill=_hex_rgba("#64748B", 150), width=2)
    draw.text((pad, foot_y), f"适用范围：{scope}", font=f_meta, fill=(200, 220, 240, 255))
    draw.text((pad, foot_y + 52), f"参考依据：{' | '.join(references)}", font=f_meta, fill=_hex_rgba("#38BDF8"))

    os.makedirs(os.path.dirname(out_png) or ".", exist_ok=True)
    bg.convert("RGB").save(out_png, "PNG")
    return {"out_png": out_png, "size": (W, H), "spec": spec}

def export_vector_svg_diagram(out_svg: str, title: str, nodes: List[Dict], scope: str) -> str:
    """Exports a clean 4-layer vector SVG schematic (grid -> orthogonal arrows -> nodes -> labels)."""
    w, h = 1600, 720
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
        '  <defs>',
        '    <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">',
        '      <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#162A46" stroke-width="1"/>',
        '    </pattern>',
        '    <marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto">',
        '      <path d="M 0 0 L 10 5 L 0 10 z" fill="#F59E0B"/>',
        '    </marker>',
        '  </defs>',
        f'  <rect width="{w}" height="{h}" fill="#0A1222"/>',
        f'  <rect width="{w}" height="{h}" fill="url(#grid)"/>',
        f'  <text x="80" y="76" font-family="Noto Sans SC, sans-serif" font-size="34" font-weight="700" fill="#F0F8FF">{html.escape(title)}</text>',
    ]
    n_cnt = len(nodes)
    step = (w - 160) // max(1, n_cnt)
    centers = [80 + i * step + step // 2 for i in range(n_cnt)]
    # Layer 2: orthogonal connectors
    for i in range(n_cnt - 1):
        lines.append(f'  <line x1="{centers[i]+130}" y1="340" x2="{centers[i+1]-134}" y2="340" stroke="#06B6D4" stroke-width="4" marker-end="url(#arr)"/>')
    # Layer 3 & 4: nodes + labels
    for cx, nd in zip(centers, nodes):
        st_key = nd.get("state", "running")
        col = STATE_SPECS[st_key]["color"]
        lines.append(f'  <rect x="{cx-130}" y="230" width="260" height="220" rx="16" fill="#10203A" stroke="{col}" stroke-width="3"/>')
        lines.append(f'  <text x="{cx}" y="272" text-anchor="middle" font-family="monospace" font-size="18" font-weight="700" fill="{col}">{st_key.upper()}</text>')
        lines.append(f'  <text x="{cx}" y="355" text-anchor="middle" font-family="Noto Sans SC, sans-serif" font-size="24" font-weight="700" fill="#F0F8FF">{html.escape(nd["label"])}</text>')
        lines.append(f'  <text x="{cx}" y="405" text-anchor="middle" font-family="monospace" font-size="16" fill="#94A3B8">{html.escape(nd["device_id"])}</text>')
    lines.append(f'  <text x="80" y="660" font-family="Noto Sans SC, sans-serif" font-size="20" fill="#94A3B8">适用范围：{html.escape(scope)}</text>')
    lines.append('</svg>')
    os.makedirs(os.path.dirname(out_svg) or ".", exist_ok=True)
    with open(out_svg, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return out_svg
