import json
import math
import struct
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def quat_from_euler_x(angle_rad: float):
    h = angle_rad * 0.5
    return (math.sin(h), 0.0, 0.0, math.cos(h))


def build_anim_glb(out_path: Path, anim_name: str, duration: float, samples: int, mode: str) -> None:
    times = [(duration * i) / max(1, samples - 1) for i in range(samples)]
    rotations = []
    translations = []

    for idx, t in enumerate(times):
        phase = (2.0 * math.pi * idx) / max(1, samples)
        if mode == "idle":
            rotations.append(quat_from_euler_x(0.03 * math.sin(phase)))
            translations.append((0.0, 0.02 * math.sin(phase), 0.0))
        elif mode == "sprint":
            rotations.append(quat_from_euler_x(0.55 * math.sin(phase)))
            translations.append((0.0, 0.12 * abs(math.sin(phase)), 0.0))
        elif mode == "jump":
            arc = math.sin(math.pi * (idx / max(1, samples - 1)))
            rotations.append(quat_from_euler_x(-0.25 * arc))
            translations.append((0.0, 0.85 * arc, 0.0))
        elif mode == "aim_shoot":
            recoil = math.exp(-6.0 * (idx / max(1, samples - 1)))
            rotations.append(quat_from_euler_x(-0.18 * recoil))
            translations.append((0.0, 0.0, -0.06 * recoil))
        else:  # drive
            rotations.append(quat_from_euler_x(0.05 * math.cos(phase)))
            translations.append((0.03 * math.sin(phase), 0.02 * abs(math.sin(phase)), 0.0))

    time_bin = bytearray()
    for t in times:
        time_bin.extend(struct.pack("<f", t))

    rot_bin = bytearray()
    for q in rotations:
        rot_bin.extend(struct.pack("<4f", *q))

    tr_bin = bytearray()
    for v in translations:
        tr_bin.extend(struct.pack("<3f", *v))

    bin_blob = time_bin + rot_bin + tr_bin
    while len(bin_blob) % 4 != 0:
        bin_blob.append(0)

    t_len = len(time_bin)
    r_len = len(rot_bin)
    tr_len = len(tr_bin)

    gltf = {
        "asset": {"version": "2.0", "generator": "WAFA_Part06_AnimBuilder"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "WAFA_Root_Mover", "rotation": [0.0, 0.0, 0.0, 1.0], "translation": [0.0, 0.0, 0.0]}],
        "animations": [
            {
                "name": anim_name,
                "channels": [
                    {"sampler": 0, "target": {"node": 0, "path": "rotation"}},
                    {"sampler": 1, "target": {"node": 0, "path": "translation"}},
                ],
                "samplers": [
                    {"input": 0, "interpolation": "LINEAR", "output": 1},
                    {"input": 0, "interpolation": "LINEAR", "output": 2},
                ],
            }
        ],
        "buffers": [{"byteLength": len(bin_blob)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": t_len},
            {"buffer": 0, "byteOffset": t_len, "byteLength": r_len},
            {"buffer": 0, "byteOffset": t_len + r_len, "byteLength": tr_len},
        ],
        "accessors": [
            {
                "bufferView": 0,
                "componentType": 5126,
                "count": samples,
                "type": "SCALAR",
                "min": [min(times)],
                "max": [max(times)],
            },
            {"bufferView": 1, "componentType": 5126, "count": samples, "type": "VEC4"},
            {"bufferView": 2, "componentType": 5126, "count": samples, "type": "VEC3"},
        ],
    }

    json_bytes = bytearray(json.dumps(gltf, separators=(",", ":")).encode("utf-8"))
    while len(json_bytes) % 4 != 0:
        json_bytes.append(0x20)
    json_raw = bytes(json_bytes)

    total_len = 12 + 8 + len(json_raw) + 8 + len(bin_blob)
    header = struct.pack("<4sII", b"glTF", 2, total_len)
    json_chunk = struct.pack("<II", len(json_raw), 0x4E4F534A) + json_raw
    bin_chunk = struct.pack("<II", len(bin_blob), 0x004E4942) + bin_blob
    out_path.write_bytes(header + json_chunk + bin_chunk)


def main() -> None:
    anim_dir = BASE_DIR / "Animations"
    ui_dir = BASE_DIR / "Audio_VFX_UI"
    anim_dir.mkdir(parents=True, exist_ok=True)
    ui_dir.mkdir(parents=True, exist_ok=True)

    anims = [
        ("Animations/WAFA_Anim_Idle.glb", "WAFA_Idle", 2.0, 24, "idle"),
        ("Animations/WAFA_Anim_Sprint.glb", "WAFA_Sprint", 0.8, 16, "sprint"),
        ("Animations/WAFA_Anim_Jump.glb", "WAFA_Jump", 1.0, 20, "jump"),
        ("Animations/WAFA_Anim_AimShoot.glb", "WAFA_AimShoot", 0.35, 12, "aim_shoot"),
        ("Animations/WAFA_Anim_Drive.glb", "WAFA_Drive", 1.2, 20, "drive"),
    ]

    generated = []
    for rel, name, dur, smp, mode in anims:
        target = BASE_DIR / rel
        build_anim_glb(target, name, dur, smp, mode)
        generated.append(rel)
        print(f"[OK] Generated {rel} ({target.stat().st_size} bytes)")

    specs = {
        "game": "WAFA",
        "part": "Part 06",
        "intro_brand": {
            "style": "dramatic_crimson_title_intro",
            "primary_color": "#D90429",
            "background": "#050506",
            "duration_seconds": 3.5,
            "skip_allowed_after_sec": 1.5,
        },
        "vfx_presets": [
            {"id": "vfx_muzzle_flash", "pool_size_android": 24, "particle_limit": 45},
            {"id": "vfx_bullet_impact", "pool_size_android": 40, "particle_limit": 30},
            {"id": "vfx_vehicle_dust", "pool_size_android": 12, "particle_limit": 35},
            {"id": "vfx_safe_zone_wall", "pool_size_android": 1, "shader_tier": "mobile_medium"},
        ],
        "audio_channels": [
            {"bus": "master", "max_polyphony_android": 24},
            {"bus": "weapons", "spatial_3d": True, "max_hearing_radius_m": 260.0},
            {"bus": "vehicles", "spatial_3d": True, "max_hearing_radius_m": 220.0},
            {"bus": "footsteps_environment", "spatial_3d": True, "max_hearing_radius_m": 65.0},
            {"bus": "ui_intro", "spatial_3d": False},
        ],
    }

    specs_rel = "Audio_VFX_UI/wafa_audio_vfx_ui.json"
    (BASE_DIR / specs_rel).write_text(json.dumps(specs, ensure_ascii=False, indent=2), encoding="utf-8")
    generated.append(specs_rel)

    manifest = {
        "package_name": "WAFA_Assets_Part06",
        "version": "0.6.0-alpha",
        "game": "WAFA",
        "description_ar": "ملفات حركات Animation بصيغة GLB وتعريفات المؤثرات والأصوات والهوية الافتتاحية لهواتف Android.",
        "dependencies": ["WAFA_Assets_Part01", "WAFA_Assets_Part02", "WAFA_Assets_Part03", "WAFA_Assets_Part04", "WAFA_Assets_Part05"],
        "files": generated + ["Tools/generate_animations_and_specs.py", "README_AR.md"],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    readme = """# WAFA Assets Part 06 — الأنيميشن والمؤثرات والأصوات والواجهة

يحتوي هذا الجزء على:
- **حركات (`Animations/`):** `Idle`، `Sprint`، `Jump`، `AimShoot`، و`Drive` بصيغة GLB القياسية.
- **المواصفات (`Audio_VFX_UI/wafa_audio_vfx_ui.json`):** إعدادات الشعار الافتتاحي الأحمر، حدود الجسيمات والصوت للأداء على Android مع 50 لاعبًا.
"""
    (BASE_DIR / "README_AR.md").write_text(readme, encoding="utf-8")


if __name__ == "__main__":
    main()
