import json
import math
import struct
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Part39Builder:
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


def save_glb(m: Part39Builder, out_path: Path, name: str, metallic: float = 0.48, roughness: float = 0.40):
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
        "asset": {"version": "2.0", "generator": "WAFA_Part39_StrikerDepot"},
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
            {"bufferView": 4} if False else {"buffer": 0, "byteOffset": o4, "byteLength": len(ib), "target": 34963},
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


def build_crimson_striker(path: Path):
    m = Part39Builder()
    armor = (0.15, 0.16, 0.18)
    suit = (0.19, 0.22, 0.20)
    crimson = (0.86, 0.03, 0.15)
    # مقاتل هجوم سريع ببدلة قتالية، درع صدري، كتافيات قرمزية، وخوذة
    m.box(-0.12, 0.45, 0.0, 0.15, 0.86, 0.16, suit)
    m.box(0.12, 0.45, 0.0, 0.15, 0.86, 0.16, suit)
    m.box(0.0, 1.15, 0.0, 0.46, 0.58, 0.25, armor)
    m.box(0.0, 1.38, 0.145, 0.25, 0.08, 0.03, crimson)
    m.box(-0.31, 1.34, 0.0, 0.18, 0.11, 0.22, crimson, rz=math.radians(10.0))
    m.box(0.31, 1.34, 0.0, 0.18, 0.11, 0.22, crimson, rz=math.radians(-10.0))
    m.box(0.0, 1.63, 0.0, 0.23, 0.24, 0.24, armor)
    save_glb(m, path, "WAFA_Character_CrimsonStriker", metallic=0.45, roughness=0.42)


def build_crimson_ammo_depot(path: Path):
    m = Part39Builder()
    base = (0.14, 0.15, 0.16)
    body = (0.21, 0.24, 0.22)
    crimson = (0.86, 0.03, 0.15)
    m.box(0.0, 0.10, 0.0, 2.30, 0.20, 1.40, base)
    m.box(0.0, 0.78, 0.0, 1.95, 1.16, 1.05, body)
    m.box(0.0, 1.42, 0.0, 2.08, 0.12, 1.18, crimson)
    m.box(0.0, 0.80, 0.55, 1.30, 0.24, 0.06, crimson)
    save_glb(m, path, "WAFA_Prop_CrimsonAmmoDepot", metallic=0.65, roughness=0.34)


def build_wardrobe_armory_30p():
    data = {
        "game": "WAFA",
        "max_players": 30,
        "rig_bones": 2000,
        "full_weight_enforced": True,
        "striker_armory_sync": {
            "character_id": "WAFA_Character_CrimsonStriker",
            "full_2000_bones_active": True,
            "max_30_players_cap": True,
            "gear_inertia_weight": 1.37,
        },
    }
    out = BASE_DIR / "Wardrobe_Armory_30P/wafa_wardrobe_armory_30p_part39.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def main():
    p1 = BASE_DIR / "Striker_And_Depot/WAFA_Character_CrimsonStriker.glb"
    p2 = BASE_DIR / "Striker_And_Depot/WAFA_Prop_CrimsonAmmoDepot.glb"
    build_crimson_striker(p1)
    build_crimson_ammo_depot(p2)
    a_path = build_wardrobe_armory_30p()

    manifest = {
        "package_name": "WAFA_Assets_Part39",
        "version": "3.9.0-striker-depot",
        "game": "WAFA",
        "description_ar": "إضافة مقاتل الهجوم القرمزي ومستودع الذخيرة ومزامنة الخزانة والعتاد لحد 30 لاعبًا مع 2000 عظمة بكامل الوزن.",
        "dependencies": [f"WAFA_Assets_Part{i:02d}" for i in range(1, 39)],
        "files": [
            "Striker_And_Depot/WAFA_Character_CrimsonStriker.glb",
            "Striker_And_Depot/WAFA_Prop_CrimsonAmmoDepot.glb",
            "Wardrobe_Armory_30P/wafa_wardrobe_armory_30p_part39.json",
            "Tools/build_part39_striker_and_depot.py",
            "README_AR.md",
        ],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 39 — مقاتل الهجوم ومستودع الذخيرة\n\nيضيف هذا الجزء مقاتل الهجوم القرمزي ومستودع الذخيرة ومزامنة الخزانة والعتاد لحد 30 لاعبًا مع 2000 عظمة بكامل الوزن.\n",
        encoding="utf-8",
    )
    print(f"[OK] Part 39 built {p1.name}, {p2.name}, and {a_path.name}")


if __name__ == "__main__":
    main()
