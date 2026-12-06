"""Engine V10.3.0 — 30fps Unidirectional Byte-Stream Animator & FFmpeg H.264/YUV420P MP4 Encoder."""
import math
import os
import subprocess
from typing import Dict, List, Optional, Tuple
from PIL import Image, ImageDraw
from .v10_1_canvas import NativeCanvas
from .v10_1_assets import AssetCatalogV105, STATE_SPECS
from .v10_2_renderer import _load_font, _hex_rgba
from .v10_1_validator import check_forbidden_glyphs

def ease_in_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 4 * t * t * t if t < 0.5 else 1 - pow(-2 * t + 2, 3) / 2

def packet_alpha(u: float) -> float:
    """V7 unidirectional fade rule: fade-in 0->0.14, steady, fade-out 0.86->1.0 (zero bounce)."""
    if u < 0.14:
        return max(0.0, u / 0.14)
    if u > 0.86:
        return max(0.0, (1.0 - u) / 0.14)
    return 1.0

class VideoAnimatorV103:
    def __init__(self, assets_root: str, resolution: str = "1080p", fps: int = 30):
        self.catalog = AssetCatalogV105(assets_root)
        self.assets_root = assets_root
        self.canvas = NativeCanvas(resolution)
        self.fps = fps

    def render_mp4_clip(
        self,
        out_mp4: str,
        duration_s: float,
        header_title: str,
        episode_tag: str,
        nodes: List[Dict],
        packet_label: str,
        subtitle: str,
        mode: str = "channel",
        mascot_id: Optional[str] = "mascot_09",
    ) -> dict:
        bad = check_forbidden_glyphs([header_title, episode_tag, packet_label, subtitle] + [n["label"] for n in nodes])
        if bad:
            raise ValueError(f"G02 forbidden glyphs: {bad}")

        c = self.canvas
        stage = c.safe_stage()
        sub_box = c.subtitle_box()
        mascot_path = self.catalog.resolve_mascot(mode, mascot_id)
        boxes = [stage, sub_box] + ([c.mascot_box()] if mascot_path else [])
        cols = c.check_collisions(boxes, min_gap_logical=12)
        if cols:
            raise ValueError(f"G09 collision: {cols}")

        # Pre-render static base layer once for high-speed 30fps rendering
        bg = Image.open(os.path.join(self.assets_root, "cover_bg_industrial_16x9.jpg")).convert("RGBA").resize((c.width, c.height), Image.Resampling.LANCZOS)
        base_draw = ImageDraw.Draw(bg)
        f_title = _load_font(c.px(32))
        f_tag = _load_font(c.px(22))
        f_label = _load_font(c.px(24))
        f_state = _load_font(c.px(18))
        f_sub = _load_font(c.px(32))
        f_pkt = _load_font(c.px(20))

        base_draw.rounded_rectangle([c.px(420), c.px(28), c.px(1500), c.px(92)], radius=c.px(14),
                                    fill=(12, 28, 52, 210), outline=_hex_rgba("#06B6D4", 180), width=max(1, c.px(2)))
        base_draw.text((c.px(960), c.px(60)), header_title, font=f_title, fill=(235, 245, 255, 255), anchor="mm")
        base_draw.rounded_rectangle([c.px(1560), c.px(34), c.px(1840), c.px(86)], radius=c.px(12),
                                    fill=(20, 38, 66, 210), outline=_hex_rgba("#F59E0B", 200), width=max(1, c.px(2)))
        base_draw.text((c.px(1700), c.px(60)), episode_tag, font=f_tag, fill=_hex_rgba("#F59E0B"), anchor="mm")
        base_draw.rounded_rectangle([stage.x1, stage.y1, stage.x2, stage.y2], radius=c.px(20),
                                    fill=(9, 21, 40, 175), outline=_hex_rgba("#38BDF8", 110), width=max(1, c.px(2)))

        n_cnt = len(nodes)
        span_w = (1760 - 160) // max(1, n_cnt)
        centers = []
        for idx, nd in enumerate(nodes):
            cx = 160 + span_w * idx + span_w // 2
            cy = 445
            centers.append((cx, cy))
            st_key = nd.get("state", "running")
            st_spec = STATE_SPECS[st_key]
            base_draw.rounded_rectangle([c.px(cx - 170), c.px(cy - 175), c.px(cx + 170), c.px(cy + 175)],
                                        radius=c.px(16), fill=(15, 32, 58, 220),
                                        outline=_hex_rgba(st_spec["color"], 230), width=max(2, c.px(st_spec["border_px"])))
            base_draw.text((c.px(cx), c.px(cy - 146)), st_key.upper(), font=f_state, fill=_hex_rgba(st_spec["color"]), anchor="mm")
            res_info = self.catalog.resolve_device(nd["device_id"], target_px=c.px(220))
            dev_fp = os.path.join(self.assets_root, os.path.relpath(res_info["device"].file_path, "assets"))
            dev_im = Image.open(dev_fp).convert("RGBA")
            dev_im.thumbnail((res_info["render_px"], res_info["render_px"]), Image.Resampling.LANCZOS)
            bg.alpha_composite(dev_im, (c.px(cx) - dev_im.width // 2, c.px(cy - 10) - dev_im.height // 2))
            base_draw.text((c.px(cx), c.px(cy + 138)), nd["label"], font=f_label, fill=(235, 245, 255, 255), anchor="mm")

        for i in range(len(centers) - 1):
            base_draw.line([(c.px(centers[i][0] + 175), c.px(445)), (c.px(centers[i+1][0] - 175), c.px(445))],
                           fill=_hex_rgba("#06B6D4", 120), width=max(2, c.px(4)))

        base_draw.rounded_rectangle([sub_box.x1, sub_box.y1, sub_box.x2, sub_box.y2], radius=c.px(14),
                                    fill=(8, 18, 34, 225), outline=_hex_rgba("#38BDF8", 140), width=max(1, c.px(2)))
        base_draw.text(((sub_box.x1 + sub_box.x2) // 2, (sub_box.y1 + sub_box.y2) // 2),
                       subtitle, font=f_sub, fill=(245, 250, 255, 255), anchor="mm")

        if mascot_path and os.path.exists(mascot_path):
            mb = c.mascot_box()
            m_im = Image.open(mascot_path).convert("RGBA")
            m_im.thumbnail((mb.x2 - mb.x1, mb.y2 - mb.y1), Image.Resampling.LANCZOS)
            bg.alpha_composite(m_im, (mb.x2 - m_im.width, mb.y2 - m_im.height))

        # Stream raw RGB24 frames directly into FFmpeg (H.264 / yuv420p)
        os.makedirs(os.path.dirname(out_mp4) or ".", exist_ok=True)
        total_frames = max(1, int(round(duration_s * self.fps)))
        cmd = [
            "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "rgb24", "-s", f"{c.width}x{c.height}", "-r", str(self.fps),
            "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast",
            "-movflags", "+faststart", out_mp4,
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        assert proc.stdin is not None

        for fi in range(total_frames):
            t_sec = fi / self.fps
            prog = fi / max(1, total_frames - 1)
            frame = bg.copy()
            ov = Image.new("RGBA", (c.width, c.height), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)

            # Top progress bar
            od.rectangle([0, 0, int(c.width * prog), max(3, c.px(5))], fill=_hex_rgba("#06B6D4", 230))

            # Unidirectional smooth byte-stream orbs + packet capsule along each link
            u = (t_sec * 0.75) % 1.0
            a = int(round(packet_alpha(u) * 255))
            eu = ease_in_out_cubic(u)
            for i in range(len(centers) - 1):
                xa, xb = centers[i][0] + 178, centers[i+1][0] - 178
                px = xa + (xb - xa) * eu
                # Comet tail
                for step in range(4, 0, -1):
                    tx = xa + (xb - xa) * max(0.0, eu - step * 0.035)
                    ta = int(a * (0.55 - step * 0.11))
                    r = c.px(8 - step)
                    od.ellipse([c.px(tx) - r, c.px(445) - r, c.px(tx) + r, c.px(445) + r], fill=_hex_rgba("#06B6D4", ta))
                r0 = c.px(9)
                od.ellipse([c.px(px) - r0, c.px(445) - r0, c.px(px) + r0, c.px(445) + r0], fill=_hex_rgba("#F59E0B", a))
                if i == 0 and a > 25:
                    od.rounded_rectangle([c.px(px - 68), c.px(390), c.px(px + 68), c.px(424)], radius=c.px(8),
                                         fill=(12, 26, 48, int(a * 0.9)), outline=_hex_rgba("#F59E0B", a), width=max(1, c.px(2)))
                    od.text((c.px(px), c.px(407)), packet_label, font=f_pkt, fill=_hex_rgba("#F59E0B", a), anchor="mm")

            # 3-bar cyan mascot equalizer when in channel mode
            if mascot_path:
                mb = c.mascot_box()
                for b_idx in range(3):
                    bh = c.px(12 + 16 * (0.5 + 0.5 * math.sin(t_sec * 9.0 + b_idx * 1.4)))
                    bx = mb.x1 - c.px(28 - b_idx * 9)
                    by = mb.y2 - c.px(28)
                    od.rectangle([bx, by - bh, bx + c.px(5), by], fill=_hex_rgba("#06B6D4", 220))

            frame.alpha_composite(ov)
            proc.stdin.write(frame.convert("RGB").tobytes())

        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg encode failed: {stderr[-400:]}")
        return {"out_mp4": out_mp4, "frames": total_frames, "fps": self.fps, "size": (c.width, c.height)}
