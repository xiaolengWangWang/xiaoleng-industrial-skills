"""Engine V10.2.0 — Native 1080p / 1440p / 4K Frame Renderer (V10.5.2 Assets + 6-State + G09 Check)."""
import os
from typing import Dict, List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont
from .v10_1_canvas import NativeCanvas
from .v10_1_assets import AssetCatalogV105, STATE_SPECS
from .v10_1_validator import check_forbidden_glyphs

FONT_CANDIDATES = [
    os.environ.get("XIAOLENG_FONT_PATH", ""),
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]

def _load_font(size_px: int) -> ImageFont.FreeTypeFont:
    for p in FONT_CANDIDATES:
        if p and os.path.exists(p):
            return ImageFont.truetype(p, size_px)
    return ImageFont.load_default()

def _hex_rgba(hx: str, alpha: int = 255) -> Tuple[int, int, int, int]:
    hx = hx.lstrip("#")
    return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16), alpha)

class NativeFrameRenderer:
    def __init__(self, assets_root: str, resolution: str = "1080p"):
        self.catalog = AssetCatalogV105(assets_root)
        self.assets_root = assets_root
        self.canvas = NativeCanvas(resolution)

    def render_topology_frame(
        self,
        out_path: str,
        header_title: str,
        episode_tag: str,
        nodes: List[Dict],  # [{"device_id": "energy_meter", "label": "三相智能电表", "state": "comm"}, ...]
        packet_bytes: List[Tuple[str, str]],  # [("01", "#06B6D4"), ("03", "#F59E0B"), ...]
        subtitle: str,
        mode: str = "channel",
        mascot_id: Optional[str] = "mascot_09",
    ) -> dict:
        # 1. Glyph gate
        bad_glyphs = check_forbidden_glyphs([header_title, episode_tag, subtitle] + [n["label"] for n in nodes])
        if bad_glyphs:
            raise ValueError(f"G02 forbidden glyphs detected: {bad_glyphs}")

        # 2. G09 collision gate on core zones
        c = self.canvas
        stage = c.safe_stage()
        sub_box = c.subtitle_box()
        check_boxes = [stage, sub_box]
        mascot_path = self.catalog.resolve_mascot(mode, mascot_id)
        if mascot_path:
            check_boxes.append(c.mascot_box())
        collisions = c.check_collisions(check_boxes, min_gap_logical=12)
        if collisions:
            raise ValueError(f"G09 layout collision detected: {collisions}")

        # 3. Background
        bg_path = os.path.join(self.assets_root, "cover_bg_industrial_16x9.jpg")
        img = Image.open(bg_path).convert("RGBA").resize((c.width, c.height), Image.Resampling.LANCZOS)
        draw = ImageDraw.Draw(img)

        # Top header bar
        f_title = _load_font(c.px(32))
        f_tag = _load_font(c.px(22))
        f_label = _load_font(c.px(24))
        f_state = _load_font(c.px(18))
        f_sub = _load_font(c.px(34))
        f_hex = _load_font(c.px(22))

        draw.rounded_rectangle([c.px(420), c.px(28), c.px(1500), c.px(92)], radius=c.px(14),
                               fill=(12, 28, 52, 210), outline=_hex_rgba("#06B6D4", 180), width=max(1, c.px(2)))
        draw.text((c.px(960), c.px(60)), header_title, font=f_title, fill=(235, 245, 255, 255), anchor="mm")

        draw.rounded_rectangle([c.px(1560), c.px(34), c.px(1840), c.px(86)], radius=c.px(12),
                               fill=(20, 38, 66, 210), outline=_hex_rgba("#F59E0B", 200), width=max(1, c.px(2)))
        draw.text((c.px(1700), c.px(60)), episode_tag, font=f_tag, fill=_hex_rgba("#F59E0B"), anchor="mm")

        # Main stage container
        draw.rounded_rectangle([stage.x1, stage.y1, stage.x2, stage.y2], radius=c.px(20),
                               fill=(9, 21, 40, 175), outline=_hex_rgba("#38BDF8", 110), width=max(1, c.px(2)))

        # Draw nodes horizontally with connecting arrows
        n_cnt = len(nodes)
        span_w = (1760 - 160) // max(1, n_cnt)
        centers = []
        for idx, nd in enumerate(nodes):
            cx = 160 + span_w * idx + span_w // 2
            cy = 420
            centers.append((cx, cy))
            st_key = nd.get("state", "running")
            st_spec = STATE_SPECS[st_key]
            card = [c.px(cx - 170), c.px(cy - 175), c.px(cx + 170), c.px(cy + 175)]
            draw.rounded_rectangle(card, radius=c.px(16), fill=(15, 32, 58, 220),
                                   outline=_hex_rgba(st_spec["color"], 230), width=max(2, c.px(st_spec["border_px"])))
            # State badge
            draw.text((c.px(cx), c.px(cy - 146)), st_key.upper(), font=f_state,
                      fill=_hex_rgba(st_spec["color"]), anchor="mm")
            # Device image
            res_info = self.catalog.resolve_device(nd["device_id"], target_px=c.px(220))
            dev_fp = os.path.join(self.assets_root, os.path.relpath(res_info["device"].file_path, "assets"))
            dev_im = Image.open(dev_fp).convert("RGBA")
            dev_im.thumbnail((res_info["render_px"], res_info["render_px"]), Image.Resampling.LANCZOS)
            img.alpha_composite(dev_im, (c.px(cx) - dev_im.width // 2, c.px(cy - 10) - dev_im.height // 2))
            draw.text((c.px(cx), c.px(cy + 138)), nd["label"], font=f_label, fill=(235, 245, 255, 255), anchor="mm")

        # Connecting arrows between adjacent nodes
        for i in range(len(centers) - 1):
            x_a, y_a = centers[i][0] + 175, centers[i][1]
            x_b, y_b = centers[i+1][0] - 175, centers[i+1][1]
            draw.line([(c.px(x_a), c.px(y_a)), (c.px(x_b), c.px(y_b))],
                      fill=_hex_rgba("#06B6D4", 220), width=max(2, c.px(4)))
            # Arrowhead
            draw.polygon([
                (c.px(x_b), c.px(y_b)),
                (c.px(x_b - 16), c.px(y_b - 9)),
                (c.px(x_b - 16), c.px(y_b + 9)),
            ], fill=_hex_rgba("#F59E0B"))

        # Segmented hex packet capsule below nodes
        if packet_bytes:
            pill_w = 110
            total_w = len(packet_bytes) * (pill_w + 10) - 10
            sx = 960 - total_w // 2
            for k, (hx_txt, hx_col) in enumerate(packet_bytes):
                px1 = sx + k * (pill_w + 10)
                draw.rounded_rectangle([c.px(px1), c.px(665), c.px(px1 + pill_w), c.px(725)],
                                       radius=c.px(10), fill=(12, 26, 48, 235),
                                       outline=_hex_rgba(hx_col, 230), width=max(1, c.px(2)))
                draw.text((c.px(px1 + pill_w // 2), c.px(695)), hx_txt, font=f_hex,
                          fill=_hex_rgba(hx_col), anchor="mm")

        # Subtitle box
        draw.rounded_rectangle([sub_box.x1, sub_box.y1, sub_box.x2, sub_box.y2], radius=c.px(14),
                               fill=(8, 18, 34, 225), outline=_hex_rgba("#38BDF8", 140), width=max(1, c.px(2)))
        draw.text(((sub_box.x1 + sub_box.x2) // 2, (sub_box.y1 + sub_box.y2) // 2),
                  subtitle, font=f_sub, fill=(245, 250, 255, 255), anchor="mm")

        # Unified 640x880 transparent mascot (zero Flood-Fill!)
        if mascot_path and os.path.exists(mascot_path):
            mb = c.mascot_box()
            m_im = Image.open(mascot_path).convert("RGBA")
            m_im.thumbnail((mb.x2 - mb.x1, mb.y2 - mb.y1), Image.Resampling.LANCZOS)
            img.alpha_composite(m_im, (mb.x2 - m_im.width, mb.y2 - m_im.height))

        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        img.convert("RGB").save(out_path, "PNG")
        return {"resolution": self.canvas.resolution, "size": (c.width, c.height), "collisions": collisions, "mascot": mascot_path}
