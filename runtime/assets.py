"""Strict registered asset lookup for the current production catalog."""
import csv
import re
from pathlib import Path
from PIL import Image

MODES = {"channel", "enterprise"}
TIERS = {"hd_1024", "legacy", "legacy_cleaned"}
DEFAULT_BACKGROUND = "assets/backgrounds/cover_bg_industrial_16x9.jpg"
PORTRAIT_BACKGROUND = "assets/backgrounds/poster_bg_vertical_9x16.jpg"
REGISTERED_BACKGROUNDS = (
    DEFAULT_BACKGROUND,
    "assets/backgrounds/stage_bg_dark_grid_16x9.jpg",
    "assets/backgrounds/enterprise_bg_clean_16x9.jpg",
    PORTRAIT_BACKGROUND,
)

class AssetCatalog:
    def __init__(self, assets_root):
        self.root = Path(assets_root).resolve(strict=True)
        self.devices = self._read("devices_registry.csv", "device_id")
        self.characters = self._read("characters_registry.csv", "character_id")

    def _read(self, name, key):
        result = {}
        with (self.root / name).open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                ident = row.get(key, "")
                if not re.fullmatch(r"[A-Za-z0-9_-]+", ident) or ident in result:
                    raise ValueError("invalid or duplicate asset id")
                result[ident] = row
        return result

    def _path(self, relative, folder):
        parts = relative.split("/")
        if len(parts) != 3 or parts[:2] != ["assets", folder] or not re.fullmatch(r"[A-Za-z0-9_-]+\.(png|jpg)", parts[2]):
            raise ValueError("invalid registered asset path")
        path = self.root / folder / parts[2]
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(self.root / folder) or (self.root / folder).is_symlink():
            raise ValueError("unsafe or missing registered asset")
        return path

    def resolve_device(self, device_id, target_px):
        if type(target_px) is not int or target_px <= 0:
            raise ValueError("target_px must be a positive integer")
        row = self.devices.get(device_id)
        if not row or row.get("availability_status") != "available":
            raise ValueError("unknown or unavailable device")
        tier = row.get("resolution_tier")
        if tier not in TIERS:
            raise ValueError("unknown resolution tier")
        path = self._path(row["file_path"], "devices")
        if path.stem != device_id:
            raise ValueError("device id/path mismatch")
        with Image.open(path) as im:
            w, h = im.size
            if im.format != "PNG" or im.mode != "RGBA" or (tier == "hd_1024" and (w,h) != (1024,1024)):
                raise ValueError("invalid device image")
            im.verify()
        limit = int(min(w,h) * 1.5) if tier != "hd_1024" else target_px
        return {"path": path, "render_px": min(target_px, limit), "needs_upscale_caution": tier != "hd_1024", "size": (w,h), "resolution_tier": tier}

    def resolve_mascot(self, mode, mascot_id):
        if mode not in MODES:
            raise ValueError("invalid delivery mode")
        if mode == "enterprise":
            if mascot_id is not None:
                raise ValueError("enterprise mode requires null mascot")
            return None
        if mascot_id is None:
            return None
        row = self.characters.get(mascot_id)
        if not row or row.get("status") != "available":
            raise ValueError("unknown or unavailable mascot")
        path = self._path(row["file_path"], "characters")
        if path.stem != mascot_id:
            raise ValueError("mascot id/path mismatch")
        with Image.open(path) as im:
            if im.format != "PNG" or im.mode != "RGBA" or im.size != (640,880):
                raise ValueError("invalid mascot image")
            im.verify()
        return path

    def canonical_device_id(self, device_id):
        current = device_id
        seen = set()
        while True:
            if current in seen:
                raise ValueError("cyclic device alias")
            seen.add(current)
            row = self.devices.get(current)
            if not row or row.get("availability_status") != "available":
                raise ValueError("unknown or unavailable device")
            target = (row.get("alias_of") or "").strip()
            if not target:
                return current
            current = target

    def has_background(self, relative):
        if relative not in REGISTERED_BACKGROUNDS:
            return False
        try:
            self._path(relative, "backgrounds")
        except ValueError:
            return False
        return True

    def resolve_background(self, relative=DEFAULT_BACKGROUND):
        if relative not in REGISTERED_BACKGROUNDS:
            raise ValueError("unregistered background asset")
        path = self._path(relative, "backgrounds")
        with Image.open(path) as im:
            if im.format not in ("JPEG", "PNG"):
                raise ValueError("invalid background image")
            im.verify()
        return path
