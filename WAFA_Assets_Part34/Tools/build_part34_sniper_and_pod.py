import json
import math
import struct
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Part34Builder:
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


def save_glb(m: Part34Builder, out_path: Path, name: str, metallic: float = 0.40, roughness: float = 0.45):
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
        "asset": {"version": "2.0", "generator": "WAFA_Part34_SniperPod"},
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


def build_crimson_sniper_v2(path: Path):
    m = Part34Builder()
    ghillie = (0.18, 0.22, 0.16)
    armor = (0.14, 0.15, 0.16)
    crimson = (0.86, 0.03, 0.15)
    rifle = (0.12, 0.12, 0.13)
    # ساقان، جذع مموه، شال قرمزي، خوذة قناص، وبندقية قنص أمامية
    m.box(-0.12, 0.45, 0.0, 0.15, 0.86, 0.16, ghillie)
    m.box(0.12, 0.45, 0.0, 0.15, 0.86, 0.16, ghillie)
    m.box(0.0, 1.15, 0.0, 0.45, 0.56, 0.24, ghillie)
    m.box(0.0, 1.35, 0.02, 0.48, 0.12, 0.28, crimson)
    m.box(0.0, 1.62, 0.0, 0.23, 0.24, 0.24, armor)
    m.box(0.14, 1.16, 0.45, 0.08, 0.10, 0.95, rifle)
    save_glb(m, path, "WAFA_Character_CrimsonSniperV2", metallic=0.38, roughness=0.48)


def build_tactical_drop_pod(path: Path):
    m = Part34Builder()
    shell = (0.17, 0.18, 0.20)
    crimson = (0.86, 0.03, 0.15)
    fin = (0.12, 0.13, 0.14)
    # كبسولة إنزال تكتيكية مع زعانف وشريط قرمزي
    m.box(0.0, 0.85, 0.0, 1.15, 1.50, 1.15, shell)
    m.box(0.0, 1.65, 0.0, 0.78, 0.24, 0.78, crimson)
    m.box(-0.68, 0.65, 0.0, 0.24, 1.10, 0.14, fin)
    m.box(0.68, 0.65, 0.0, 0.24, 1.10, 0.14, fin)
    m.box(0.0, 0.65, -0.68, 0.14, 1.10, 0.24, fin)
    m.box(0.0, 0.65, 0.68, 0.14, 1.10, 0.24, fin)
    save_glb(m, path, "WAFA_Prop_TacticalDropPod", metallic=0.64, roughness=0.34)


def build_wardrobe_matrix_profile():
    data = {
        "game": "WAFA",
        "max_players": 30,
        "rig_bones": 2000,
        "full_weight_enforced": True,
        "loadout_matrix": [
            {"role": "RECON_SNIPER", "character": "WAFA_Character_CrimsonSniperV2", "gear_weight_scale": 1.32},
            {"role": "SQUAD_COMMANDER", "character": "WAFA_Character_CrimsonCommander", "gear_weight_scale": 1.40},
            {"role": "WARDROBE_VANGUARD", "character": "WAFA_Character_WardrobePreset", "gear_weight_scale": 1.35},
        ],
    }
    out = BASE_DIR / "Wardrobe_Matrix/wafa_wardrobe_loadout_matrix_part34.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def main():
    p1 = BASE_DIR / "Sniper_And_Pod/WAFA_Character_CrimsonSniperV2.glb"
    p2 = BASE_DIR / "Sniper_And_Pod/WAFA_Prop_TacticalDropPod.glb"
    build_crimson_sniper_v2(p1)
    build_tactical_drop_pod(p2)
    m_path = build_wardrobe_matrix_profile()

    manifest = {
        "package_name": "WAFA_Assets_Part34",
        "version": "3.4.0-sniper-pod",
        "game": "WAFA",
        "description_ar": "إضافة شخصية القناص القرمزي وكبسولة الإنزال التكتيكي ومصفوفة الأزياء والحركة لحد 30 لاعبًا مع 2000 عظمة بكامل الوزن.",
        "dependencies": [f"WAFA_Assets_Part{i:02d}" for i in range(1, 34)],
        "files": [
            "Sniper_And_Pod/WAFA_Character_CrimsonSniperV2.glb",
            "Sniper_And_Pod/WAFA_Prop_TacticalDropPod.glb",
            "Wardrobe_Matrix/wafa_wardrobe_loadout_matrix_part34.json",
            "Tools/build_part34_sniper_and_pod.py",
            "README_AR.md",
        ],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 34 — القناص القرمزي وكبسولة الإنزال\n\nيضيف هذا الجزء شخصية القناص القرمزي وكبسولة الإنزال التكتيكي ومصفوفة الخزانة لحد 30 لاعبًا مع 2000 عظمة بكامل الوزن.\n",
        encoding="utf-8",
    )
    print(f"[OK] Part 34 built {p1.name}, {p2.name}, and {m_path.name}")


if __name__ == "__main__":
    main()
