import json
import math
import struct
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class MeshBuilder:
    def __init__(self):
        self.positions = []
        self.normals = []
        self.colors = []
        self.indices = []

    def add_quad(self, p0, p1, p2, p3, color):
        base = len(self.positions)
        ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        n = (nx / ln, ny / ln, nz / ln)
        for p in (p0, p1, p2, p3):
            self.positions.append(p)
            self.normals.append(n)
            self.colors.append(color)
        self.indices.extend([base, base + 1, base + 2, base, base + 2, base + 3])

    def add_box(self, cx, cy, cz, sx, sy, sz, color):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        v = [
            (cx - hx, cy - hy, cz - hz),
            (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy + hy, cz - hz),
            (cx - hx, cy + hy, cz - hz),
            (cx - hx, cy - hy, cz + hz),
            (cx + hx, cy - hy, cz + hz),
            (cx + hx, cy + hy, cz + hz),
            (cx - hx, cy + hy, cz + hz),
        ]
        self.add_quad(v[4], v[5], v[6], v[7], color)  # +Z
        self.add_quad(v[1], v[0], v[3], v[2], color)  # -Z
        self.add_quad(v[5], v[1], v[2], v[6], color)  # +X
        self.add_quad(v[0], v[4], v[7], v[3], color)  # -X
        self.add_quad(v[7], v[6], v[2], v[3], color)  # +Y
        self.add_quad(v[0], v[1], v[5], v[4], color)  # -Y

    def add_wheel(self, cx, cy, cz, radius, width, tire_color=(0.10, 0.10, 0.11), rim_color=(0.45, 0.45, 0.48)):
        segs = 12
        hw = width * 0.5
        for i in range(segs):
            a0 = (2.0 * math.pi * i) / segs
            a1 = (2.0 * math.pi * (i + 1)) / segs
            y0, z0 = cy + math.cos(a0) * radius, cz + math.sin(a0) * radius
            y1, z1 = cy + math.cos(a1) * radius, cz + math.sin(a1) * radius
            # سطح الإطار الخارجي
            self.add_quad(
                (cx - hw, y0, z0),
                (cx + hw, y0, z0),
                (cx + hw, y1, z1),
                (cx - hw, y1, z1),
                tire_color,
            )
            # جانبا العجلة
            self.add_quad(
                (cx + hw, cy, cz),
                (cx + hw, y0, z0),
                (cx + hw, y1, z1),
                (cx + hw, cy, cz),
                rim_color,
            )
            self.add_quad(
                (cx - hw, cy, cz),
                (cx - hw, y1, z1),
                (cx - hw, y0, z0),
                (cx - hw, cy, cz),
                rim_color,
            )


def export_glb(builder: MeshBuilder, out_path: Path, mesh_name: str, metallic: float = 0.25, roughness: float = 0.65) -> None:
    pos_bin = bytearray()
    norm_bin = bytearray()
    col_bin = bytearray()
    idx_bin = bytearray()

    min_p = [float("inf"), float("inf"), float("inf")]
    max_p = [float("-inf"), float("-inf"), float("-inf")]

    for p, n, c in zip(builder.positions, builder.normals, builder.colors):
        for i in range(3):
            if p[i] < min_p[i]:
                min_p[i] = p[i]
            if p[i] > max_p[i]:
                max_p[i] = p[i]
        pos_bin.extend(struct.pack("<3f", *p))
        norm_bin.extend(struct.pack("<3f", *n))
        col_bin.extend(struct.pack("<3f", *c))

    for idx in builder.indices:
        idx_bin.extend(struct.pack("<I", idx))

    bin_blob = pos_bin + norm_bin + col_bin + idx_bin
    while len(bin_blob) % 4 != 0:
        bin_blob.append(0)

    v_count = len(builder.positions)
    i_count = len(builder.indices)
    pos_len = len(pos_bin)
    norm_len = len(norm_bin)
    col_len = len(col_bin)
    idx_len = len(idx_bin)

    gltf = {
        "asset": {"version": "2.0", "generator": "WAFA_Part05_AssetsBuilder"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": mesh_name}],
        "meshes": [
            {
                "name": mesh_name,
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1, "COLOR_0": 2},
                        "indices": 3,
                        "material": 0,
                    }
                ],
            }
        ],
        "materials": [
            {
                "name": f"{mesh_name}_Mat",
                "pbrMetallicRoughness": {"metallicFactor": metallic, "roughnessFactor": roughness},
            }
        ],
        "buffers": [{"byteLength": len(bin_blob)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": pos_len, "target": 34962},
            {"buffer": 0, "byteOffset": pos_len, "byteLength": norm_len, "target": 34962},
            {"buffer": 0, "byteOffset": pos_len + norm_len, "byteLength": col_len, "target": 34962},
            {"buffer": 0, "byteOffset": pos_len + norm_len + col_len, "byteLength": idx_len, "target": 34963},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": v_count, "type": "VEC3", "min": min_p, "max": max_p},
            {"bufferView": 1, "componentType": 5126, "count": v_count, "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": v_count, "type": "VEC3"},
            {"bufferView": 3, "componentType": 5125, "count": i_count, "type": "SCALAR"},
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


def build_tactical_4x4(out_path: Path) -> None:
    mb = MeshBuilder()
    body = (0.28, 0.33, 0.24)
    trim = (0.14, 0.15, 0.14)
    # الهيكل السفلي والكابينة والصندوق الخلفي
    mb.add_box(0.0, 0.85, 0.0, 2.05, 0.55, 4.4, body)
    mb.add_box(0.0, 1.38, 0.35, 1.85, 0.62, 1.65, body)
    mb.add_box(0.0, 1.25, -1.25, 1.90, 0.45, 1.55, trim)
    # الصدام الأمامي والشبكة
    mb.add_box(0.0, 0.75, 2.28, 2.12, 0.35, 0.25, trim)
    # 4 عجلات
    for wx in (-1.05, 1.05):
        for wz in (1.35, -1.35):
            mb.add_wheel(wx, 0.48, wz, 0.48, 0.34)
    export_glb(mb, out_path, "WAFA_Vehicle_Tactical4x4", metallic=0.35, roughness=0.55)


def build_armored_truck(out_path: Path) -> None:
    mb = MeshBuilder()
    armor = (0.22, 0.25, 0.22)
    dark = (0.12, 0.12, 0.13)
    mb.add_box(0.0, 1.05, 0.0, 2.45, 0.65, 6.2, armor)
    mb.add_box(0.0, 1.75, 1.65, 2.30, 0.95, 2.0, armor)
    mb.add_box(0.0, 1.85, -1.25, 2.38, 1.15, 3.6, armor)
    mb.add_box(0.0, 0.90, 3.22, 2.50, 0.45, 0.35, dark)
    # 6 عجلات
    for wx in (-1.25, 1.25):
        for wz in (2.1, -0.7, -2.1):
            mb.add_wheel(wx, 0.58, wz, 0.58, 0.42)
    export_glb(mb, out_path, "WAFA_Vehicle_ArmoredTruck", metallic=0.45, roughness=0.50)


def build_fast_buggy(out_path: Path) -> None:
    mb = MeshBuilder()
    frame = (0.68, 0.18, 0.14)
    cage = (0.18, 0.18, 0.20)
    mb.add_box(0.0, 0.68, 0.0, 1.75, 0.42, 3.5, frame)
    mb.add_box(0.0, 1.22, -0.15, 1.45, 0.68, 1.5, cage)
    for wx in (-0.98, 0.98):
        for wz in (1.18, -1.18):
            mb.add_wheel(wx, 0.45, wz, 0.45, 0.32)
    export_glb(mb, out_path, "WAFA_Vehicle_FastBuggy", metallic=0.30, roughness=0.60)


def build_assault_rifle(out_path: Path) -> None:
    mb = MeshBuilder()
    metal = (0.16, 0.17, 0.19)
    polymer = (0.24, 0.22, 0.18)
    # المستقبل والسبطانة والأخمص والمخزن والمنظار
    mb.add_box(0.0, 0.08, 0.0, 0.06, 0.09, 0.42, metal)
    mb.add_box(0.0, 0.09, 0.38, 0.03, 0.03, 0.36, metal)
    mb.add_box(0.0, 0.07, -0.34, 0.055, 0.11, 0.28, polymer)
    mb.add_box(0.0, -0.05, 0.06, 0.045, 0.18, 0.08, polymer)
    mb.add_box(0.0, 0.15, 0.02, 0.045, 0.05, 0.14, metal)
    export_glb(mb, out_path, "WAFA_Weapon_AssaultRifle", metallic=0.70, roughness=0.35)


def build_smg(out_path: Path) -> None:
    mb = MeshBuilder()
    metal = (0.20, 0.21, 0.23)
    grip = (0.12, 0.12, 0.13)
    mb.add_box(0.0, 0.07, 0.02, 0.055, 0.08, 0.28, metal)
    mb.add_box(0.0, 0.08, 0.22, 0.025, 0.025, 0.14, metal)
    mb.add_box(0.0, -0.04, 0.04, 0.04, 0.14, 0.06, grip)
    mb.add_box(0.0, 0.08, -0.20, 0.035, 0.04, 0.16, metal)
    export_glb(mb, out_path, "WAFA_Weapon_SMG", metallic=0.65, roughness=0.40)


def build_helmet(out_path: Path) -> None:
    mb = MeshBuilder()
    olive = (0.27, 0.31, 0.22)
    strap = (0.12, 0.12, 0.12)
    mb.add_box(0.0, 0.08, 0.0, 0.24, 0.18, 0.26, olive)
    mb.add_box(0.0, 0.16, 0.0, 0.20, 0.06, 0.22, olive)
    mb.add_box(0.0, 0.01, 0.02, 0.22, 0.08, 0.18, strap)
    export_glb(mb, out_path, "WAFA_Gear_TacticalHelmet", metallic=0.20, roughness=0.60)


def build_backpack(out_path: Path) -> None:
    mb = MeshBuilder()
    sand = (0.58, 0.50, 0.36)
    pouch = (0.46, 0.40, 0.29)
    mb.add_box(0.0, 0.0, 0.0, 0.34, 0.44, 0.18, sand)
    mb.add_box(0.0, -0.04, -0.11, 0.28, 0.24, 0.08, pouch)
    export_glb(mb, out_path, "WAFA_Gear_CombatBackpack", metallic=0.05, roughness=0.80)


def build_armor_vest(out_path: Path) -> None:
    mb = MeshBuilder()
    vest = (0.18, 0.20, 0.18)
    plate = (0.28, 0.28, 0.26)
    mb.add_box(0.0, 0.0, 0.0, 0.38, 0.42, 0.22, vest)
    mb.add_box(0.0, 0.02, 0.12, 0.26, 0.30, 0.04, plate)
    mb.add_box(0.0, 0.02, -0.12, 0.26, 0.30, 0.04, plate)
    export_glb(mb, out_path, "WAFA_Gear_ArmorVest", metallic=0.35, roughness=0.55)


def main() -> None:
    v_dir = BASE_DIR / "Vehicles"
    w_dir = BASE_DIR / "Weapons"
    g_dir = BASE_DIR / "Gear"
    for d in (v_dir, w_dir, g_dir):
        d.mkdir(parents=True, exist_ok=True)

    outputs = [
        ("Vehicles/WAFA_Vehicle_Tactical4x4.glb", build_tactical_4x4),
        ("Vehicles/WAFA_Vehicle_ArmoredTruck.glb", build_armored_truck),
        ("Vehicles/WAFA_Vehicle_FastBuggy.glb", build_fast_buggy),
        ("Weapons/WAFA_Weapon_AssaultRifle.glb", build_assault_rifle),
        ("Weapons/WAFA_Weapon_SMG.glb", build_smg),
        ("Gear/WAFA_Gear_TacticalHelmet.glb", build_helmet),
        ("Gear/WAFA_Gear_CombatBackpack.glb", build_backpack),
        ("Gear/WAFA_Gear_ArmorVest.glb", build_armor_vest),
    ]

    generated_files = []
    for rel, fn in outputs:
        target = BASE_DIR / rel
        fn(target)
        generated_files.append(rel)
        print(f"[OK] Generated {rel} ({target.stat().st_size} bytes)")

    manifest = {
        "package_name": "WAFA_Assets_Part05",
        "version": "0.5.0-alpha",
        "game": "WAFA",
        "description_ar": "المركبات التكتيكية الثلاث، الأسلحة الأولية، ومعدات الخوذة والحقيبة والسترة بصيغة GLB.",
        "dependencies": ["WAFA_Assets_Part01", "WAFA_Assets_Part02", "WAFA_Assets_Part03", "WAFA_Assets_Part04"],
        "files": generated_files + ["Tools/generate_vehicles_weapons_gear.py", "README_AR.md"],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    readme = """# WAFA Assets Part 05 — المركبات والأسلحة والمعدات

يحتوي هذا الجزء على نماذج ثلاثية الأبعاد بصيغة GLB قابلة للاستيراد والاختبار:
- **المركبات (`Vehicles/`):** `tactical_4x4`، `armored_truck`، `fast_buggy` المتوافقة مع `vehicle_spawns` في `Part 04`.
- **الأسلحة (`Weapons/`):** بندقية هجومية `AssaultRifle` ورشاش خفيف `SMG`.
- **المعدات (`Gear/`):** خوذة تكتيكية `TacticalHelmet`، حقيبة قتالية `CombatBackpack`، وسترة واقية `ArmorVest`.
"""
    (BASE_DIR / "README_AR.md").write_text(readme, encoding="utf-8")


if __name__ == "__main__":
    main()
