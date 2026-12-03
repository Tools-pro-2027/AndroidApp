import json
import math
import struct
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Part31Builder:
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


def save_glb(m: Part31Builder, out_path: Path, name: str, metallic: float = 0.55, roughness: float = 0.36):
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
        "asset": {"version": "2.0", "generator": "WAFA_Part31_Match30Exo"},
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


def build_crimson_exo_rig(path: Path):
    m = Part31Builder()
    frame = (0.16, 0.17, 0.18)
    plate = (0.24, 0.27, 0.22)
    crimson = (0.86, 0.03, 0.15)
    m.box(0.0, 1.12, -0.14, 0.14, 0.92, 0.12, frame)
    m.box(-0.34, 1.36, 0.0, 0.24, 0.18, 0.26, plate, rz=math.radians(14.0))
    m.box(0.34, 1.36, 0.0, 0.24, 0.18, 0.26, plate, rz=math.radians(-14.0))
    m.box(-0.15, 0.52, -0.02, 0.12, 0.88, 0.14, frame)
    m.box(0.15, 0.52, -0.02, 0.12, 0.88, 0.14, frame)
    m.box(0.0, 1.24, -0.21, 0.22, 0.16, 0.05, crimson)
    save_glb(m, path, "WAFA_Gear_CrimsonExoRig", metallic=0.72, roughness=0.30)


def build_tactical_locker(path: Path):
    m = Part31Builder()
    cabinet = (0.18, 0.20, 0.22)
    trim = (0.11, 0.12, 0.13)
    crimson = (0.85, 0.03, 0.15)
    m.box(0.0, 1.05, 0.0, 1.35, 2.10, 0.72, cabinet)
    m.box(0.0, 2.13, 0.0, 1.42, 0.08, 0.78, trim)
    m.box(0.0, 0.03, 0.0, 1.42, 0.06, 0.78, trim)
    m.box(0.0, 1.55, 0.375, 0.85, 0.12, 0.03, crimson)
    save_glb(m, path, "WAFA_Prop_TacticalLocker", metallic=0.58, roughness=0.38)


def build_match30_max_weight_profile():
    profile = {
        "game": "WAFA",
        "match_capacity": {
            "max_players": 30,
            "mode_label": "MAX_30_PLAYERS_FULL_WEIGHT",
        },
        "bones_2000_full_power": {
            "total_bones": 2000,
            "force_full_2000_bones": True,
            "weight_multiplier": 1.35,
            "cloth_and_gear_inertia": 0.92,
            "heavy_footstep_impulse": 1.28,
        },
    }
    out = BASE_DIR / "Match30_HeavyRig/match30_full_2000bones_weight.json"
    out.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def main():
    p1 = BASE_DIR / "Exo_And_Locker/WAFA_Gear_CrimsonExoRig.glb"
    p2 = BASE_DIR / "Exo_And_Locker/WAFA_Prop_TacticalLocker.glb"
    build_crimson_exo_rig(p1)
    build_tactical_locker(p2)
    m_path = build_match30_max_weight_profile()

    manifest = {
        "package_name": "WAFA_Assets_Part31",
        "version": "3.1.0-match30-maxweight",
        "game": "WAFA",
        "description_ar": "ضبط المباراة حتى 30 لاعبًا كحد أقصى مع تفعيل 2000 عظمة بكامل الثقل والوزن ومجسمي هيكل قرمزي وخزانة.",
        "dependencies": [f"WAFA_Assets_Part{i:02d}" for i in range(1, 31)],
        "files": [
            "Exo_And_Locker/WAFA_Gear_CrimsonExoRig.glb",
            "Exo_And_Locker/WAFA_Prop_TacticalLocker.glb",
            "Match30_HeavyRig/match30_full_2000bones_weight.json",
            "Tools/build_part31_match30_and_exo.py",
            "README_AR.md",
        ],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 31 — حد 30 لاعبًا و2000 عظمة بأقصى وزن وحضور\n\nيضبط سعة المباراة حتى 30 لاعبًا ويفعّل 2000 عظمة بأقصى وزن وحركة.\n",
        encoding="utf-8",
    )
    print(f"[OK] Part 31 built {p1.name}, {p2.name}, and {m_path.name}")


if __name__ == "__main__":
    main()
