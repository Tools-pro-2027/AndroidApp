import json
import math
import struct
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class DetailedPartBuilder:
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

    def box(self, cx, cy, cz, sx, sy, sz, col, rx=0.0, ry=0.0, rz=0.0):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        pts = [
            (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
            (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz),
        ]
        crx, srx = math.cos(rx), math.sin(rx)
        cry, sry = math.cos(ry), math.sin(ry)
        crz, srz = math.cos(rz), math.sin(rz)
        v = []
        for x, y, z in pts:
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


def save_glb(m: DetailedPartBuilder, out_path: Path, name: str, metallic: float = 0.35, roughness: float = 0.52):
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
        "asset": {"version": "2.0", "generator": "WAFA_Part19_SniperRadar"},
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


def build_sniper_rifle(path: Path):
    m = DetailedPartBuilder()
    body = (0.14, 0.15, 0.16)
    stock = (0.28, 0.24, 0.16)
    scope = (0.10, 0.11, 0.12)
    crimson = (0.85, 0.03, 0.15)
    # هيكل البندقية الطويل والسبطانة
    m.box(0.0, 0.08, 0.05, 0.06, 0.09, 0.65, body)
    m.box(0.0, 0.09, 0.56, 0.028, 0.028, 0.52, body)
    # أخمص خلفي ومنظار بعيد المدى
    m.box(0.0, 0.05, -0.44, 0.055, 0.13, 0.34, stock)
    m.box(0.0, 0.165, 0.04, 0.052, 0.052, 0.28, scope)
    # لمسة حمراء على المقبض/السبطانة
    m.box(0.0, 0.09, 0.32, 0.066, 0.02, 0.05, crimson)
    save_glb(m, path, "WAFA_Weapon_SniperRifle", metallic=0.80, roughness=0.28)


def build_radar_tower(path: Path):
    m = DetailedPartBuilder()
    steel = (0.36, 0.38, 0.40)
    dark = (0.16, 0.17, 0.18)
    crimson = (0.85, 0.03, 0.15)
    # قاعدة وعمود ودعامات متقاطعة
    m.box(0.0, 0.30, 0.0, 3.6, 0.60, 3.6, dark)
    m.box(0.0, 4.5, 0.0, 0.55, 8.4, 0.55, steel)
    m.box(0.0, 3.2, 0.0, 2.2, 0.18, 2.2, dark)
    m.box(0.0, 6.2, 0.0, 1.6, 0.18, 1.6, dark)
    # طبق الرادار والمنارة الحمراء
    m.box(0.0, 9.1, 0.2, 2.4, 1.1, 0.35, steel, rx=math.radians(-18.0))
    m.box(0.0, 9.85, 0.0, 0.42, 0.35, 0.42, crimson)
    save_glb(m, path, "WAFA_Prop_RadarTower", metallic=0.65, roughness=0.45)


def main():
    sniper_p = BASE_DIR / "Weapons_And_Towers/WAFA_Weapon_SniperRifle.glb"
    tower_p = BASE_DIR / "Weapons_And_Towers/WAFA_Prop_RadarTower.glb"
    build_sniper_rifle(sniper_p)
    build_radar_tower(tower_p)

    # إطارات حركة للتعليق والتمايل للمركبات عند السرعة والانعطاف
    vehicle_motion = {
        "game": "WAFA",
        "suspension_clip": [
            {"t": 0.0, "body_roll_deg": 0.0, "body_pitch_deg": 0.0, "wheel_spin_deg": 0.0},
            {"t": 0.25, "body_roll_deg": -4.2, "body_pitch_deg": 2.1, "wheel_spin_deg": 90.0},
            {"t": 0.5, "body_roll_deg": 0.0, "body_pitch_deg": -1.4, "wheel_spin_deg": 180.0},
            {"t": 0.75, "body_roll_deg": 4.2, "body_pitch_deg": 2.1, "wheel_spin_deg": 270.0},
            {"t": 1.0, "body_roll_deg": 0.0, "body_pitch_deg": 0.0, "wheel_spin_deg": 360.0},
        ],
    }
    vm_path = BASE_DIR / "Vehicle_Physics/vehicle_suspension_and_terrain.json"
    vm_path.write_text(json.dumps(vehicle_motion, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest = {
        "package_name": "WAFA_Assets_Part19",
        "version": "1.9.0-sniper-radar",
        "game": "WAFA",
        "description_ar": "مجسم بندقية قنص وبرج رادار تكتيكي مع إطارات حركة تعليق المركبات وتمايل الهيكل.",
        "dependencies": [f"WAFA_Assets_Part{i:02d}" for i in range(1, 19)],
        "files": [
            "Weapons_And_Towers/WAFA_Weapon_SniperRifle.glb",
            "Weapons_And_Towers/WAFA_Prop_RadarTower.glb",
            "Vehicle_Physics/vehicle_suspension_and_terrain.json",
            "Tools/build_part19_vehicles_and_sniper.py",
            "README_AR.md",
        ],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 19 — القناص وبرج الرادار وحركة تعليق المركبات\n\nيضيف هذا الجزء مجسم بندقية قنص وبرج رادار وإطارات حركة تعليق المركبات.\n",
        encoding="utf-8",
    )
    print("[OK] Part 19 generated sniper rifle, radar tower, and vehicle motion.")


if __name__ == "__main__":
    main()
