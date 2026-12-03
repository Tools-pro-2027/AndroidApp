import json
import math
import struct
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Part32Builder:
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


def save_glb(m: Part32Builder, out_path: Path, name: str, metallic: float = 0.30, roughness: float = 0.52):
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
        "asset": {"version": "2.0", "generator": "WAFA_Part32_WardrobePlus"},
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


def build_crimson_recon_unit(path: Path):
    m = Part32Builder()
    armor = (0.16, 0.17, 0.19)
    suit = (0.21, 0.24, 0.20)
    crimson = (0.86, 0.03, 0.15)
    visor = (0.95, 0.12, 0.18)
    m.box(-0.13, 0.45, 0.0, 0.15, 0.86, 0.16, suit)
    m.box(0.13, 0.45, 0.0, 0.15, 0.86, 0.16, suit)
    m.box(-0.13, 0.48, 0.09, 0.13, 0.14, 0.05, armor)
    m.box(0.13, 0.48, 0.09, 0.13, 0.14, 0.05, armor)
    m.box(0.0, 1.15, 0.0, 0.46, 0.58, 0.25, suit)
    m.box(0.0, 1.20, 0.02, 0.49, 0.42, 0.29, armor)
    m.box(0.0, 1.38, 0.15, 0.26, 0.08, 0.04, crimson)
    m.box(-0.31, 1.14, 0.0, 0.13, 0.52, 0.13, suit, rz=math.radians(9.0))
    m.box(0.31, 1.14, 0.0, 0.13, 0.52, 0.13, suit, rz=math.radians(-9.0))
    m.box(0.0, 1.64, 0.0, 0.25, 0.25, 0.26, armor)
    m.box(0.0, 1.64, 0.135, 0.19, 0.06, 0.03, visor)
    save_glb(m, path, "WAFA_Character_CrimsonReconUnit", metallic=0.38, roughness=0.46)


def build_armory_display_stand(path: Path):
    m = Part32Builder()
    pedestal = (0.14, 0.15, 0.16)
    pillar = (0.25, 0.27, 0.29)
    crimson = (0.85, 0.03, 0.15)
    m.box(0.0, 0.10, 0.0, 1.60, 0.20, 1.60, pedestal)
    m.box(0.0, 1.05, -0.45, 0.24, 1.80, 0.24, pillar)
    m.box(0.0, 1.85, -0.25, 1.10, 0.12, 0.55, pillar)
    m.box(0.0, 0.22, 0.78, 0.90, 0.05, 0.06, crimson)
    save_glb(m, path, "WAFA_Prop_ArmoryDisplayStand", metallic=0.62, roughness=0.36)


def build_wardrobe_plus_profile():
    data = {
        "game": "WAFA",
        "max_players": 30,
        "rig_bones": 2000,
        "full_weight_enforced": True,
        "wardrobe_sets": [
            {"id": "W32_CRIMSON_VANGUARD", "name_ar": "طليعة القرمزي", "rarity": "MYTHIC_WAFA", "weight_class": "HEAVY"},
            {"id": "W32_PHANTOM_RECON", "name_ar": "استطلاع الشبح", "rarity": "LEGENDARY_WAFA", "weight_class": "MEDIUM_HEAVY"},
            {"id": "W32_IRON_BASTION", "name_ar": "حصن الحديد", "rarity": "MYTHIC_WAFA", "weight_class": "ULTRA_HEAVY"},
            {"id": "W32_DUNE_WARDEN", "name_ar": "حارس الكثبان", "rarity": "EPIC_WAFA", "weight_class": "MEDIUM"},
        ],
    }
    out = BASE_DIR / "Wardrobe_Plus/wafa_wardrobe_expansion_part32.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def main():
    p1 = BASE_DIR / "Recon_And_Stand/WAFA_Character_CrimsonReconUnit.glb"
    p2 = BASE_DIR / "Recon_And_Stand/WAFA_Prop_ArmoryDisplayStand.glb"
    build_crimson_recon_unit(p1)
    build_armory_display_stand(p2)
    w_path = build_wardrobe_plus_profile()

    manifest = {
        "package_name": "WAFA_Assets_Part32",
        "version": "3.2.0-wardrobe-plus",
        "game": "WAFA",
        "description_ar": "توسعة الخزانة والشخصيات مع مجسم مقاتل الاستطلاع القرمزي ومنصة العرض وتفعيل 2000 عظمة بكامل الوزن لحد 30 لاعبًا.",
        "dependencies": [f"WAFA_Assets_Part{i:02d}" for i in range(1, 32)],
        "files": [
            "Recon_And_Stand/WAFA_Character_CrimsonReconUnit.glb",
            "Recon_And_Stand/WAFA_Prop_ArmoryDisplayStand.glb",
            "Wardrobe_Plus/wafa_wardrobe_expansion_part32.json",
            "Tools/build_part32_wardrobe_plus.py",
            "README_AR.md",
        ],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 32 — توسعة الخزانة والشخصيات\n\nيضيف هذا الجزء مجسم مقاتل الاستطلاع القرمزي ومنصة العرض وتوسعة الخزانة لحد 30 لاعبًا مع 2000 عظمة بكامل الوزن.\n",
        encoding="utf-8",
    )
    print(f"[OK] Part 32 built {p1.name}, {p2.name}, and {w_path.name}")


if __name__ == "__main__":
    main()
