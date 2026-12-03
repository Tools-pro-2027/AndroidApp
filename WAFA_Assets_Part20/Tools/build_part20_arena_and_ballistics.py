import json
import math
import struct
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class ArenaBuilder:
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

    def build_terrain_grid(self, size=24.0, grid=12):
        step = size / grid
        half = size * 0.5
        for gx in range(grid):
            for gz in range(grid):
                x0 = -half + gx * step
                x1 = x0 + step
                z0 = -half + gz * step
                z1 = z0 + step

                def h_at(x, z):
                    return 0.65 * math.sin(x * 0.22) * math.cos(z * 0.22) + 0.25 * math.sin((x + z) * 0.35)

                p00 = (x0, h_at(x0, z0), z0)
                p10 = (x1, h_at(x1, z0), z0)
                p11 = (x1, h_at(x1, z1), z1)
                p01 = (x0, h_at(x0, z1), z1)
                c = (0.19, 0.28, 0.16) if ((gx + gz) % 2 == 0) else (0.23, 0.31, 0.18)
                self.tri(p00, p11, p10, (0, 0), (1, 1), (1, 0), c)
                self.tri(p00, p01, p11, (0, 0), (0, 1), (1, 1), c)


def save_glb(m: ArenaBuilder, out_path: Path, name: str):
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
        "asset": {"version": "2.0", "generator": "WAFA_Part20_CombatArena"},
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
            "pbrMetallicRoughness": {"metallicFactor": 0.25, "roughnessFactor": 0.62}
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


def build_combat_arena(path: Path):
    m = ArenaBuilder()
    m.build_terrain_grid(size=22.0, grid=14)
    # حاجز أكياس رمل في المقدمة
    for i in range(-2, 3):
        m.box(i * 0.72, 0.35, 2.2, 0.68, 0.42, 0.46, (0.58, 0.49, 0.34))
    # مقاتل متمركز خلف الحاجز
    m.box(0.0, 0.65, 1.0, 0.46, 0.62, 0.26, (0.21, 0.25, 0.19))
    m.box(0.0, 1.15, 1.02, 0.24, 0.26, 0.24, (0.76, 0.56, 0.43))
    m.box(0.0, 1.24, 1.02, 0.28, 0.18, 0.29, (0.14, 0.15, 0.14))
    # برج مراقبة ومنارة حمراء لهوية WAFA
    m.box(-5.5, 2.5, -4.5, 1.2, 5.0, 1.2, (0.35, 0.37, 0.39))
    m.box(-5.5, 5.2, -4.5, 0.65, 0.45, 0.65, (0.85, 0.03, 0.15))
    save_glb(m, path, "WAFA_Scene_CombatArena")


def simulate_ballistics_step():
    # محاكاة مسار قذيفة مع الجاذبية والانخفاض وامتصاص الدرع
    v0 = 140.0  # م/ث
    angle_rad = math.radians(1.8)
    g = 9.81
    armor = 50.0
    hp = 100.0
    base_damage = 42.0

    steps = []
    for k in range(1, 6):
        t = k * 0.12
        dist = v0 * math.cos(angle_rad) * t
        drop = v0 * math.sin(angle_rad) * t - 0.5 * g * (t ** 2)
        steps.append({"step": k, "t_sec": round(t, 2), "range_m": round(dist, 2), "drop_m": round(drop, 3)})

    absorbed = min(armor, base_damage * 0.45)
    armor_after = max(0.0, armor - absorbed)
    hp_after = max(0.0, hp - (base_damage - absorbed))
    result = {
        "game": "WAFA",
        "ballistics_sample": steps,
        "armor_before": armor,
        "armor_after": round(armor_after, 1),
        "hp_before": hp,
        "hp_after": round(hp_after, 1),
    }
    out = BASE_DIR / "Combat_Sim/ballistics_and_armor_sim.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def main():
    arena_p = BASE_DIR / "Arena_Scenes/WAFA_Scene_CombatArena.glb"
    build_combat_arena(arena_p)
    sim_p = simulate_ballistics_step()

    manifest = {
        "package_name": "WAFA_Assets_Part20",
        "version": "2.0.0-arena",
        "game": "WAFA",
        "description_ar": "مشهد ساحة قتال تفاعلي متعدد الأصول مع محاكاة مسار القذيفة وامتصاص الدروع.",
        "dependencies": [f"WAFA_Assets_Part{i:02d}" for i in range(1, 20)],
        "files": [
            "Arena_Scenes/WAFA_Scene_CombatArena.glb",
            "Combat_Sim/ballistics_and_armor_sim.json",
            "Tools/build_part20_arena_and_ballistics.py",
            "README_AR.md",
        ],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 20 — مشهد ساحة القتال ومحاكاة المقذوفات والدروع\n\nيضيف هذا الجزء مشهد ساحة قتال ثلاثي الأبعاد ومحاكاة لمسار القذيفة وتأثير الدروع.\n",
        encoding="utf-8",
    )
    print(f"[OK] Part 20 built {arena_p.name} ({arena_p.stat().st_size} bytes) and {sim_p.name}")


if __name__ == "__main__":
    main()
