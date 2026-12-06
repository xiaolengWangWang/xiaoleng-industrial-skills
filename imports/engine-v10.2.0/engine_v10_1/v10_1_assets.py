"""Engine V10.1.0 — V10.5.2 Asset Loader, 6-state Hex/Motion Specs & Enterprise Guard."""
import csv
import os
from dataclasses import dataclass
from typing import Dict, Optional

STATE_SPECS: Dict[str, dict] = {
    "idle":    {"color": "#64748B", "glow": "#38BDF8", "border_px": 1.5, "dash": None,  "pulse_hz": 0.0, "saturation": 1.0,  "opacity": 1.0},
    "running": {"color": "#10B981", "glow": "#22D3EE", "border_px": 2.0, "dash": None,  "pulse_hz": 1.0, "saturation": 1.0,  "opacity": 1.0},
    "comm":    {"color": "#06B6D4", "glow": "#F59E0B", "border_px": 2.0, "dash": None,  "pulse_hz": 1.5, "saturation": 1.0,  "opacity": 1.0},
    "alarm":   {"color": "#F59E0B", "glow": "#FEF3C7", "border_px": 2.5, "dash": None,  "pulse_hz": 1.2, "saturation": 1.0,  "opacity": 1.0},
    "fault":   {"color": "#EF4444", "glow": "#FCA5A5", "border_px": 3.0, "dash": (8,6), "pulse_hz": 2.0, "saturation": 1.0,  "opacity": 1.0},
    "offline": {"color": "#475569", "glow": "#334155", "border_px": 1.5, "dash": (6,6), "pulse_hz": 0.0, "saturation": 0.15, "opacity": 0.65},
}

LEGACY_MAX_UPSCALE = 1.5

@dataclass(frozen=True)
class DeviceAsset:
    device_id: str
    display_name: str
    category: str
    file_path: str
    availability_status: str
    resolution_tier: str

class AssetCatalogV105:
    def __init__(self, assets_root: str):
        self.assets_root = assets_root
        self.devices: Dict[str, DeviceAsset] = {}
        reg_csv = os.path.join(assets_root, "devices_registry.csv")
        if os.path.exists(reg_csv):
            with open(reg_csv, encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    self.devices[row["device_id"]] = DeviceAsset(
                        device_id=row["device_id"],
                        display_name=row["display_name"],
                        category=row["category"],
                        file_path=row["file_path"],
                        availability_status=row.get("availability_status", "available"),
                        resolution_tier=row.get("resolution_tier", "legacy"),
                    )

    def resolve_device(self, device_id: str, target_px: int, orig_short_side: int = 320) -> dict:
        if device_id not in self.devices:
            raise KeyError(f"Unknown device_id: {device_id}")
        dev = self.devices[device_id]
        if dev.availability_status != "available":
            raise ValueError(f"Device {device_id} is not available: {dev.availability_status}")
        needs_caution = False
        safe_px = target_px
        if dev.resolution_tier != "hd_1024":
            max_px = int(round(orig_short_side * LEGACY_MAX_UPSCALE))
            if target_px > max_px:
                needs_caution = True
                safe_px = max_px
        return {
            "device": dev,
            "render_px": safe_px,
            "needs_upscale_caution": needs_caution,
        }

    def resolve_mascot(self, mode: str, mascot_id: Optional[str]) -> Optional[str]:
        """Enforces enterprise zero-brand rule and returns unified 640x880 transparent PNG path (no Flood-Fill)."""
        if mode == "enterprise":
            if mascot_id not in (None, "", "none"):
                raise ValueError("Enterprise mode strictly forbids mascot assets (must be None/'none').")
            return None
        if not mascot_id or mascot_id == "none":
            return None
        fn = f"{mascot_id}.png" if not mascot_id.endswith(".png") else mascot_id
        for cand in (os.path.join(self.assets_root, "characters", fn), os.path.join(self.assets_root, fn)):
            if os.path.exists(cand):
                return cand
        return os.path.join(self.assets_root, fn)
