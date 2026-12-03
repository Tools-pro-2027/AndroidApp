import json
import math
from pathlib import Path


def load_world_phases(world_json_path: Path) -> list:
    if not world_json_path.exists():
        return [{"phase": 1, "radius": 1050.0, "shrink_seconds": 120, "damage_per_sec": 2}]
    data = json.loads(world_json_path.read_text(encoding="utf-8"))
    return data.get("safe_zone_phases", [])


def distance_2d(x1: float, z1: float, x2: float, z2: float) -> float:
    return math.hypot(x1 - x2, z1 - z2)


def is_outside_safe_zone(px: float, pz: float, cx: float, cz: float, radius: float) -> bool:
    return distance_2d(px, pz, cx, cz) > radius


def apply_zone_damage(current_hp: int, dps: int, dt_seconds: float) -> int:
    dmg = int(math.ceil(dps * dt_seconds))
    return max(0, current_hp - dmg)


if __name__ == "__main__":
    w_path = Path.home() / "WAFA_Project/WAFA_Assets_Part04/World/world_layout.json"
    phases = load_world_phases(w_path)
    outside = is_outside_safe_zone(1100.0, 0.0, 0.0, 0.0, phases[0]["radius"])
    hp_after = apply_zone_damage(100, phases[0]["damage_per_sec"], 2.0)
    print(f"[OK] Phases loaded: {len(phases)} | Outside P1: {outside} | HP after 2s: {hp_after}")
