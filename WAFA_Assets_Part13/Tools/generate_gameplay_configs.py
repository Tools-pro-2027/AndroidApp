import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def main() -> None:
    hud_cfg = {
        "game": "WAFA",
        "orientation": "landscape",
        "touch_controls": {
            "left_joystick": {"x_norm": 0.14, "y_norm": 0.72, "radius_dp": 68, "sprint_lock_threshold": 0.88},
            "fire_button_left": {"x_norm": 0.12, "y_norm": 0.44, "size_dp": 58},
            "fire_button_right": {"x_norm": 0.86, "y_norm": 0.68, "size_dp": 72},
            "aim_ads_button": {"x_norm": 0.90, "y_norm": 0.44, "size_dp": 56},
            "jump_button": {"x_norm": 0.92, "y_norm": 0.56, "size_dp": 52},
            "crouch_button": {"x_norm": 0.82, "y_norm": 0.84, "size_dp": 50},
            "reload_button": {"x_norm": 0.75, "y_norm": 0.84, "size_dp": 48},
            "wardrobe_preview_gesture": {"rotate_sensitivity": 1.35, "zoom_min": 1.2, "zoom_max": 3.4},
        },
        "camera_tps": {
            "fov_deg": 68.0,
            "shoulder_offset": [0.55, 1.55, -2.65],
            "ads_offset": [0.35, 1.62, -1.35],
        },
    }

    balance_cfg = {
        "game": "WAFA",
        "weapons": [
            {
                "id": "WAFA_Weapon_AssaultRifle",
                "name_ar": "بندقية WAFA الهجومية",
                "damage": 34,
                "fire_rate_rpm": 620,
                "mag_size": 30,
                "reload_sec": 2.1,
                "effective_range_m": 180.0,
            },
            {
                "id": "WAFA_Weapon_SMG",
                "name_ar": "رشاش WAFA السريع",
                "damage": 24,
                "fire_rate_rpm": 850,
                "mag_size": 35,
                "reload_sec": 1.6,
                "effective_range_m": 75.0,
            },
        ],
        "vehicles": [
            {"id": "tactical_4x4", "max_speed_kmh": 95, "seats": 4, "hp": 1200},
            {"id": "armored_truck", "max_speed_kmh": 72, "seats": 6, "hp": 2200},
            {"id": "fast_buggy", "max_speed_kmh": 115, "seats": 2, "hp": 800},
        ],
    }

    cfg_dir = BASE_DIR / "Gameplay_Configs"
    (cfg_dir / "mobile_hud_controls.json").write_text(json.dumps(hud_cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    (cfg_dir / "weapon_vehicle_stats.json").write_text(json.dumps(balance_cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest = {
        "package_name": "WAFA_Assets_Part13",
        "version": "1.3.0-beta",
        "game": "WAFA",
        "description_ar": "أداة اختبار الاتصال الفعلي بين هاتفين على Wi-Fi Hotspot بدون إنترنت وإعدادات تحكم اللمس وموازنة الأسلحة والمركبات.",
        "dependencies": [f"WAFA_Assets_Part{i:02d}" for i in range(1, 13)],
        "files": [
            "Network_Tools/hotspot_two_device_test.py",
            "Gameplay_Configs/mobile_hud_controls.json",
            "Gameplay_Configs/weapon_vehicle_stats.json",
            "Tools/generate_gameplay_configs.py",
            "README_AR.md",
        ],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 13 — اختبار Hotspot بين جهازين وإعدادات التحكم والقتال\n\n- لتجربة جهازين: افتح نقطة اتصال Wi-Fi Hotspot على الهاتف الأول وشغّل `python hotspot_two_device_test.py host`، وعلى الهاتف الثاني المتصل به شغّل `python hotspot_two_device_test.py client <IP_الهاتف_الأول>`.\n",
        encoding="utf-8",
    )
    print("[OK] Generated Part 13 gameplay configs and manifest.")


if __name__ == "__main__":
    main()
