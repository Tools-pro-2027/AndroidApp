import json
import math
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
WORLD_DIR = BASE_DIR / "World"


def build_world_layout() -> dict:
    world_data = {
        "game": "WAFA",
        "part": "Part 04",
        "map_name": "WAFA_Main_Island",
        "dimensions_meters": {"width": 2400.0, "length": 2400.0, "sea_level": 0.0},
        "max_players": 50,
        "orientation": "landscape",
        "platform_target": "Android",
        "zones": [
            {
                "id": "zone_central_city",
                "name_ar": "المدينة المركزية",
                "type": "urban_enterable",
                "center": {"x": 0.0, "y": 18.0, "z": 0.0},
                "radius": 380.0,
                "enterable_buildings_count": 28,
                "loot_density": "high",
            },
            {
                "id": "zone_military_base",
                "name_ar": "القاعدة العسكرية",
                "type": "military",
                "center": {"x": -680.0, "y": 32.0, "z": -540.0},
                "radius": 290.0,
                "enterable_buildings_count": 14,
                "loot_density": "very_high",
            },
            {
                "id": "zone_industrial_plant",
                "name_ar": "المنطقة الصناعية",
                "type": "industrial",
                "center": {"x": 640.0, "y": 14.0, "z": -480.0},
                "radius": 310.0,
                "enterable_buildings_count": 16,
                "loot_density": "high",
            },
            {
                "id": "zone_highland_peaks",
                "name_ar": "مرتفعات الجبال وأبراج المراقبة",
                "type": "mountain_watchtowers",
                "center": {"x": -520.0, "y": 145.0, "z": 620.0},
                "radius": 360.0,
                "watchtowers_count": 6,
                "loot_density": "medium",
            },
            {
                "id": "zone_dense_forest",
                "name_ar": "الغابة الكثيفة",
                "type": "forest_rocks",
                "center": {"x": 560.0, "y": 28.0, "z": 580.0},
                "radius": 350.0,
                "loot_density": "medium",
            },
            {
                "id": "zone_coastal_beaches",
                "name_ar": "الشواطئ والجسور الساحلية",
                "type": "beach_bridges",
                "center": {"x": 0.0, "y": 3.0, "z": -920.0},
                "radius": 420.0,
                "bridges_count": 4,
                "loot_density": "medium",
            },
        ],
        "roads_and_bridges": [
            {"id": "ring_road_main", "width": 14.0, "surface": "asphalt"},
            {"id": "north_south_highway", "width": 16.0, "surface": "asphalt"},
            {"id": "coastal_bridge_01", "width": 12.0, "length": 180.0, "surface": "concrete_steel"},
            {"id": "coastal_bridge_02", "width": 12.0, "length": 180.0, "surface": "concrete_steel"},
        ],
        "vehicle_spawns": [
            {"id": "veh_01", "type": "tactical_4x4", "pos": {"x": 60.0, "y": 18.0, "z": 85.0}},
            {"id": "veh_02", "type": "tactical_4x4", "pos": {"x": -620.0, "y": 32.0, "z": -500.0}},
            {"id": "veh_03", "type": "armored_truck", "pos": {"x": 590.0, "y": 14.0, "z": -430.0}},
            {"id": "veh_04", "type": "fast_buggy", "pos": {"x": 20.0, "y": 3.0, "z": -860.0}},
            {"id": "veh_05", "type": "tactical_4x4", "pos": {"x": 510.0, "y": 28.0, "z": 520.0}},
        ],
        "safe_zone_phases": [
            {"phase": 1, "radius": 1050.0, "shrink_seconds": 120, "damage_per_sec": 2},
            {"phase": 2, "radius": 680.0, "shrink_seconds": 90, "damage_per_sec": 5},
            {"phase": 3, "radius": 380.0, "shrink_seconds": 75, "damage_per_sec": 10},
            {"phase": 4, "radius": 160.0, "shrink_seconds": 60, "damage_per_sec": 18},
            {"phase": 5, "radius": 45.0, "shrink_seconds": 45, "damage_per_sec": 30},
        ],
    }

    loot_spawns = []
    categories = ["weapon_ar", "weapon_smg", "armor_vest", "helmet", "medkit", "ammo"]
    idx = 1
    for z in world_data["zones"]:
        c = z["center"]
        r = min(z["radius"] * 0.65, 200.0)
        for k in range(12):
            angle = (2.0 * math.pi * k) / 12.0
            loot_spawns.append({
                "id": f"loot_{idx:03d}",
                "zone_id": z["id"],
                "category": categories[idx % len(categories)],
                "pos": {
                    "x": round(c["x"] + math.cos(angle) * r, 2),
                    "y": round(c["y"], 2),
                    "z": round(c["z"] + math.sin(angle) * r, 2),
                },
            })
            idx += 1

    world_data["loot_spawns"] = loot_spawns
    return world_data


def main() -> None:
    WORLD_DIR.mkdir(parents=True, exist_ok=True)
    world_data = build_world_layout()

    (WORLD_DIR / "world_layout.json").write_text(
        json.dumps(world_data, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    manifest = {
        "package_name": "WAFA_Assets_Part04",
        "version": "0.4.0-alpha",
        "game": "WAFA",
        "description_ar": "مخطط الخريطة الرئيسية ثلاثية الأبعاد، المناطق، الطرق والجسور، المركبات، الدوائر الآمنة، ونقاط الغنائم لـ 50 لاعبًا.",
        "dependencies": ["WAFA_Assets_Part01", "WAFA_Assets_Part02", "WAFA_Assets_Part03"],
        "files": [
            "World/world_layout.json",
            "Tools/build_world_layout.py",
            "README_AR.md",
        ],
    }
    (BASE_DIR / "asset_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    readme_ar = """# WAFA Assets Part 04 — الخريطة الرئيسية وتوزيع العالم

هذا الجزء يضع البنية الهندسية والمنطقية للخريطة الرئيسية للعبة **WAFA** (2400m × 2400m) لـ 50 لاعبًا على منصة Android:
- **المدينة المركزية:** مبانٍ قابلة للدخول وتوزيع غنائم مرتفع.
- **القاعدة العسكرية والمنطقة الصناعية:** نقاط اشتباك رئيسية ومعدات متقدمة.
- **المرتفعات وأبراج المراقبة:** نقاط قناصة واستطلاع.
- **الغابة والشواطئ والجسور:** تنوع تضاريسي ومسارات حركة للمركبات.
"""
    (BASE_DIR / "README_AR.md").write_text(readme_ar, encoding="utf-8")
    print("[OK] Generated WAFA_Assets_Part04 files.")


if __name__ == "__main__":
    main()
