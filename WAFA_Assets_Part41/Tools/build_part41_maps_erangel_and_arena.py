import json
import math
import struct
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Part41Builder:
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


def save_glb(m: Part41Builder, out_path: Path, name: str, metallic: float = 0.25, roughness: float = 0.65):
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
        "asset": {"version": "2.0", "generator": "WAFA_Part41_Maps"},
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


def build_erangel_wide_map(path: Path):
    m = Part41Builder()
    grass = (0.18, 0.25, 0.16)
    road = (0.15, 0.16, 0.17)
    building = (0.24, 0.25, 0.23)
    crimson = (0.86, 0.03, 0.15)
    # أرضية إرانغيل الواسعة + طرق متقاطعة + مجمعات ومخابئ + برج قرمزي مركزي
    m.box(0.0, -0.10, 0.0, 24.0, 0.20, 24.0, grass)
    m.box(0.0, 0.01, 0.0, 24.0, 0.03, 1.8, road)
    m.box(0.0, 0.01, 0.0, 1.8, 0.03, 24.0, road)
    for bx, bz, sx, sy, sz in [
        (-6.5, -6.0, 2.6, 2.2, 2.4),
        (6.8, -5.5, 3.0, 2.8, 2.2),
        (-7.0, 6.5, 2.8, 1.8, 2.8),
        (6.2, 6.8, 2.4, 2.5, 2.4),
    ]:
        m.box(bx, sy * 0.5, bz, sx, sy, sz, building)
    m.box(0.0, 1.8, 0.0, 1.6, 3.6, 1.6, building)
    m.box(0.0, 3.7, 0.0, 2.1, 0.25, 2.1, crimson)
    save_glb(m, path, "WAFA_Map_ErangelWide", metallic=0.22, roughness=0.68)


def build_arena_grid_map(path: Path):
    m = Part41Builder()
    floor = (0.16, 0.17, 0.19)
    divider = (0.24, 0.26, 0.28)
    crimson = (0.86, 0.03, 0.15)
    # ساحة شبكية متعددة القطاعات مع حواجز قتالية وعلامات قرمزية
    m.box(0.0, -0.10, 0.0, 12.0, 0.20, 12.0, floor)
    for d in (-3.0, 0.0, 3.0):
        m.box(d, 0.01, 0.0, 0.12, 0.03, 12.0, crimson if d == 0.0 else divider)
        m.box(0.0, 0.01, d, 12.0, 0.03, 0.12, crimson if d == 0.0 else divider)
    for cx, cz in [(-4.5, -4.5), (4.5, -4.5), (-4.5, 4.5), (4.5, 4.5), (0.0, 0.0)]:
        m.box(cx, 0.65, cz, 1.5, 1.3, 1.5, divider)
    save_glb(m, path, "WAFA_Map_ArenaGrid", metallic=0.45, roughness=0.45)


def build_maps_manifest():
    data = {
        "game": "WAFA",
        "max_players": 30,
        "rig_bones": 2000,
        "full_weight_enforced": True,
        "maps": [
            {
                "id": "WAFA_MAP_ERANGEL_WIDE",
                "name_ar": "خريطة إرانغيل الواسعة",
                "type": "BATTLE_ROYALE_WIDE",
                "glb": "Maps_GLB/WAFA_Map_ErangelWide.glb",
                "max_players": 30,
            },
            {
                "id": "WAFA_MAP_ARENA_GRID",
                "name_ar": "خريطة الساحة الشبكية",
                "type": "TACTICAL_ARENA_GRID",
                "glb": "Maps_GLB/WAFA_Map_ArenaGrid.glb",
                "supported_grids": ["1x1", "2x2", "3x3", "4x4", "5x5", "6x6"],
                "default_grid": "4x4",
                "max_players": 30,
            },
        ],
    }
    out = BASE_DIR / "Maps_Data/wafa_maps_erangel_and_arena_part41.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def main():
    p1 = BASE_DIR / "Maps_GLB/WAFA_Map_ErangelWide.glb"
    p2 = BASE_DIR / "Maps_GLB/WAFA_Map_ArenaGrid.glb"
    build_erangel_wide_map(p1)
    build_arena_grid_map(p2)
    m_path = build_maps_manifest()

    manifest = {
        "package_name": "WAFA_Assets_Part41",
        "version": "4.1.0-maps-erangel-arena",
        "game": "WAFA",
        "description_ar": "إضافة خريطة إرانغيل الواسعة وخريطة الساحة الشبكية (1x1، 2x2، 3x3، 4x4، إلخ) لحد 30 لاعبًا مع 2000 عظمة بكامل الوزن.",
        "dependencies": [f"WAFA_Assets_Part{i:02d}" for i in range(1, 41)],
        "files": [
            "Maps_GLB/WAFA_Map_ErangelWide.glb",
            "Maps_GLB/WAFA_Map_ArenaGrid.glb",
            "Maps_Data/wafa_maps_erangel_and_arena_part41.json",
            "Tools/build_part41_maps_erangel_and_arena.py",
            "README_AR.md",
        ],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 41 — خريطة إرانغيل وخريطة الساحة الشبكية\n\nيضيف هذا الجزء خريطة إرانغيل الواسعة وخريطة الساحة الداعمة لمقاسات 1x1، 2x2، 3x3، 4x4 وغيرها لحد 30 لاعبًا مع 2000 عظمة بكامل الوزن.\n",
        encoding="utf-8",
    )
    print(f"[OK] Part 41 built {p1.name}, {p2.name}, and {m_path.name}")


if __name__ == "__main__":
    main()
