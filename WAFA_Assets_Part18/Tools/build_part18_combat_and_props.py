import json
import math
import struct
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class CombatMeshBuilder:
    def __init__(self):
        self.pos = []
        self.norm = []
        self.uv = []
        self.col = []
        self.idx = []

    def tri(self, p0, p1, p2, uv0, uv1, uv2, col):
        b = len(self.pos)
        ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        n = (nx / ln, ny / ln, nz / ln)
        for p, u in ((p0, uv0), (p1, uv1), (p2, uv2)):
            self.pos.append(p)
            self.norm.append(n)
            self.uv.append(u)
            self.col.append(col)
        self.idx.extend([b, b + 1, b + 2])

    def segment(self, cx, cy, cz, sx, sy, sz, col, rx=0.0, ry=0.0, rz=0.0):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        raw_pts = [
            (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
            (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz),
        ]
        crx, srx = math.cos(rx), math.sin(rx)
        cry, sry = math.cos(ry), math.sin(ry)
        crz, srz = math.cos(rz), math.sin(rz)

        v = []
        for x, y, z in raw_pts:
            # تدوير X ثم Y ثم Z
            y1, z1 = y * crx - z * srx, y * srx + z * crx
            x2, z2 = x * cry + z1 * sry, -x * sry + z1 * cry
            x3, y3 = x2 * crz - y1 * srz, x2 * srz + y1 * crz
            v.append((cx + x3, cy + y3, cz + z2))

        faces = [
            (4, 5, 6, 7), (1, 0, 3, 2),
            (7, 6, 2, 3), (0, 1, 5, 4),
            (5, 1, 2, 6), (0, 4, 7, 3),
        ]
        for a, b, c_i, d in faces:
            self.tri(v[a], v[b], v[c_i], (0, 0), (1, 0), (1, 1), col)
            self.tri(v[a], v[c_i], v[d], (0, 0), (1, 1), (0, 1), col)


def save_glb(m: CombatMeshBuilder, out_path: Path, name: str, metallic: float = 0.2, roughness: float = 0.65):
    pb, nb, ub, cb, ib = bytearray(), bytearray(), bytearray(), bytearray(), bytearray()
    mn, mx = [1e9, 1e9, 1e9], [-1e9, -1e9, -1e9]
    for p, n, u, c in zip(m.pos, m.norm, m.uv, m.col):
        for i in range(3):
            mn[i] = min(mn[i], p[i])
            mx[i] = max(mx[i], p[i])
        pb.extend(struct.pack("<3f", *p))
        nb.extend(struct.pack("<3f", *n))
        ub.extend(struct.pack("<2f", *u))
        cb.extend(struct.pack("<3f", *c))
    for k in m.idx:
        ib.extend(struct.pack("<I", k))

    blob = pb + nb + ub + cb + ib
    while len(blob) % 4 != 0:
        blob.append(0)

    o0 = 0
    o1 = o0 + len(pb)
    o2 = o1 + len(nb)
    o3 = o2 + len(ub)
    o4 = o3 + len(cb)

    gltf = {
        "asset": {"version": "2.0", "generator": "WAFA_Part18_CombatProps"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": name}],
        "meshes": [{
            "name": name,
            "primitives": [{
                "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2, "COLOR_0": 3},
                "indices": 4,
                "material": 0
            }]
        }],
        "materials": [{
            "name": f"{name}_Mat",
            "pbrMetallicRoughness": {"metallicFactor": metallic, "roughnessFactor": roughness}
        }],
        "buffers": [{"byteLength": len(blob)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": o0, "byteLength": len(pb), "target": 34962},
            {"buffer": 0, "byteOffset": o1, "byteLength": len(nb), "target": 34962},
            {"buffer": 0, "byteOffset": o2, "byteLength": len(ub), "target": 34962},
            {"buffer": 0, "byteOffset": o3, "byteLength": len(cb), "target": 34962},
            {"buffer": 0, "byteOffset": o4, "byteLength": len(ib), "target": 34963},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(m.pos), "type": "VEC3", "min": mn, "max": mx},
            {"bufferView": 1, "componentType": 5126, "count": len(m.pos), "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": len(m.pos), "type": "VEC2"},
            {"bufferView": 3, "componentType": 5126, "count": len(m.pos), "type": "VEC3"},
            {"bufferView": 4, "componentType": 5125, "count": len(m.idx), "type": "SCALAR"},
        ],
    }

    jb = bytearray(json.dumps(gltf, separators=(",", ":")).encode("utf-8"))
    while len(jb) % 4 != 0:
        jb.append(0x20)
    jraw = bytes(jb)
    total = 12 + 8 + len(jraw) + 8 + len(blob)
    out_path.write_bytes(
        struct.pack("<4sII", b"glTF", 2, total)
        + struct.pack("<II", len(jraw), 0x4E4F534A) + jraw
        + struct.pack("<II", len(blob), 0x004E4942) + blob
    )


def build_sandbag_barricade(path: Path):
    m = CombatMeshBuilder()
    bag = (0.58, 0.49, 0.34)
    crimson = (0.84, 0.03, 0.15)
    # صف سفلي من أكياس الرمل وصف علوي متداخل
    for i in range(-2, 3):
        m.segment(i * 0.68, 0.18, 0.0, 0.64, 0.34, 0.44, bag, ry=math.radians(i * 2.5))
    for i in range(-1, 2):
        m.segment(i * 0.68, 0.50, 0.02, 0.64, 0.32, 0.42, bag, ry=math.radians(-i * 3.0))
    # علامة تحذير/هوية حمراء صغيرة على الحاجز
    m.segment(0.0, 0.68, 0.23, 0.24, 0.06, 0.04, crimson)
    save_glb(m, path, "WAFA_Prop_BarricadeSandbag", metallic=0.05, roughness=0.82)


def build_tactical_helmet_v2(path: Path):
    m = CombatMeshBuilder()
    shell = (0.15, 0.17, 0.15)
    rail = (0.24, 0.25, 0.26)
    crimson = (0.85, 0.04, 0.16)
    m.segment(0.0, 0.10, 0.0, 0.26, 0.20, 0.28, shell)
    m.segment(0.0, 0.12, 0.15, 0.07, 0.07, 0.05, rail)
    m.segment(0.14, 0.11, 0.0, 0.02, 0.04, 0.16, rail)
    m.segment(-0.14, 0.11, 0.0, 0.02, 0.04, 0.16, rail)
    m.segment(0.0, 0.21, -0.02, 0.12, 0.03, 0.18, crimson)
    save_glb(m, path, "WAFA_Gear_TacticalHelmetV2", metallic=0.45, roughness=0.42)


def main():
    p1 = BASE_DIR / "Props_And_Gear/WAFA_Prop_BarricadeSandbag.glb"
    p2 = BASE_DIR / "Props_And_Gear/WAFA_Gear_TacticalHelmetV2.glb"
    build_sandbag_barricade(p1)
    build_tactical_helmet_v2(p2)

    combat_motion_cfg = {
        "game": "WAFA",
        "aim_transition_sec": 0.16,
        "ads_fov_deg": 48.0,
        "hip_fov_deg": 68.0,
        "recoil_profiles": {
            "WAFA_Weapon_AssaultRifle": {"pitch_kick_deg": 1.35, "yaw_jitter_deg": 0.45, "recovery_rate": 9.5},
            "WAFA_Weapon_SMG": {"pitch_kick_deg": 0.95, "yaw_jitter_deg": 0.65, "recovery_rate": 11.0},
        },
        "camera_shake": {
            "sprint_amplitude": 0.035,
            "explosion_amplitude": 0.24,
            "vehicle_bump_amplitude": 0.08,
        },
    }
    cfg_path = BASE_DIR / "Combat_Motion/camera_aim_recoil_system.json"
    cfg_path.write_text(json.dumps(combat_motion_cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest = {
        "package_name": "WAFA_Assets_Part18",
        "version": "1.8.0-combat",
        "game": "WAFA",
        "description_ar": "مجسمات حاجز أكياس رمل وخوذة تكتيكية مطورة مع نظام حركة الكاميرا والتصويب والارتداد.",
        "dependencies": [f"WAFA_Assets_Part{i:02d}" for i in range(1, 18)],
        "files": [
            "Props_And_Gear/WAFA_Prop_BarricadeSandbag.glb",
            "Props_And_Gear/WAFA_Gear_TacticalHelmetV2.glb",
            "Combat_Motion/camera_aim_recoil_system.json",
            "Tools/build_part18_combat_and_props.py",
            "README_AR.md",
        ],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 18 — حركة التصويب والارتداد ومجسمات الاشتباك\n\nيضيف هذا الجزء مجسمات حاجز الرمل وخوذة تكتيكية مطورة ونظام التصويب والارتداد واهتزاز الكاميرا.\n",
        encoding="utf-8",
    )
    print("[OK] Part 18 generated models and combat motion config.")


if __name__ == "__main__":
    main()
