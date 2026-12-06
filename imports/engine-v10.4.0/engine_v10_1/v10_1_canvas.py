"""Engine V10.1.0 — Native 1080p / 1440p / 4K resolution-independent canvas & collision detector."""
from dataclasses import dataclass
from typing import List, Tuple

PRESETS = {
    "1080p": (1920, 1080),
    "1440p": (2560, 1440),
    "4k": (3840, 2160),
}

@dataclass(frozen=True)
class BBox:
    name: str
    x1: int
    y1: int
    x2: int
    y2: int

    def intersects(self, other: "BBox", min_gap: int = 0) -> bool:
        return not (
            self.x2 + min_gap <= other.x1
            or other.x2 + min_gap <= self.x1
            or self.y2 + min_gap <= other.y1
            or other.y2 + min_gap <= self.y1
        )

class NativeCanvas:
    """Scales logical 1920x1080 layout coordinates natively to 1080p / 1440p / 4K without raster upscaling."""
    def __init__(self, resolution: str = "1080p"):
        if resolution not in PRESETS:
            raise ValueError(f"Unsupported resolution: {resolution}. Choose from {list(PRESETS)}")
        self.resolution = resolution
        self.width, self.height = PRESETS[resolution]
        self.scale = self.height / 1080.0

    def px(self, logical_px: float) -> int:
        return int(round(logical_px * self.scale))

    def rect(self, name: str, x1: float, y1: float, x2: float, y2: float) -> BBox:
        return BBox(name, self.px(x1), self.px(y1), self.px(x2), self.px(y2))

    def safe_stage(self) -> BBox:
        return self.rect("main_stage", 80, 115, 1840, 855)

    def mascot_box(self) -> BBox:
        # Unified 640x880 mascot scaled to max_h=195 -> w=142, anchored bottom_y=1062, right_x=1880
        return self.rect("mascot", 1880 - 142, 1062 - 195, 1880, 1062)

    def subtitle_box(self) -> BBox:
        return self.rect("subtitle", 160, 895, 1710, 1055)

    def check_collisions(self, boxes: List[BBox], min_gap_logical: int = 12) -> List[Tuple[str, str]]:
        """G09 frame layout collision check: detects unintended overlaps or out-of-bounds boxes."""
        gap = self.px(min_gap_logical)
        issues: List[Tuple[str, str]] = []
        for b in boxes:
            if b.x1 < 0 or b.y1 < 0 or b.x2 > self.width or b.y2 > self.height:
                issues.append((b.name, "OUT_OF_BOUNDS"))
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                if boxes[i].intersects(boxes[j], min_gap=gap):
                    issues.append((boxes[i].name, boxes[j].name))
        return issues
