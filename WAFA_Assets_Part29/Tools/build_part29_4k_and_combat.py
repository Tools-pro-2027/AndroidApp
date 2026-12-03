import json
import math
import struct
import zlib
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def write_png_rgb_stream(path: Path, width: int, height: int, row_fn) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    compressor = zlib.compressobj(level=1)
    with path.open("wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")

        def chunk(tag: bytes, data: bytes) -> bytes:
            crc = zlib.crc32(tag + data) & 0xFFFFFFFF
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

        ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
        f.write(chunk(b"IHDR", ihdr))

        for y in range(height):
            line = bytearray(1 + width * 3)
            line[0] = 0
            line[1:] = row_fn(y, width, height)
            comp = compressor.compress(bytes(line))
            if comp:
                f.write(chunk(b"IDAT", comp))
        tail = compressor.flush()
        if tail:
            f.write(chunk(b"IDAT", tail))
        f.write(chunk(b"IEND", b""))


def albedo_4k_row(y: int, w: int, h: int) -> bytes:
    row = bytearray(w * 3)
    ny = y / h
    s_y = math.cos(ny * math.pi * 16.0)
    for x in range(w):
        nx = x / w
        camo = 0.5 + 0.5 * math.sin(nx * math.pi * 16.0 + s_y)
        micro = (((x * 1664525 + y * 1013904223) >> 22) & 31) / 31.0
        r = int(max(20, min(230, 58 + camo * 48 + micro * 22)))
        g = int(max(22, min(225, 66 + (1.0 - camo) * 44 + micro * 20)))
        b = int(max(20, min(210, 54 + camo * 30 + micro * 18)))
        if (x & 511) < 2 and (y & 511) < 32:
            r, g, b = 215, 12, 38
        idx = x * 3
        row[idx], row[idx + 1], row[idx + 2] = r, g, b
    return bytes(row)


def normal_4k_row(y: int, w: int, h: int) -> bytes:
    row = bytearray(w * 3)
    ny = y / h
    sy32 = math.sin(ny * math.pi * 32.0) * 0.35
    sy24 = 0.15 * math.cos(ny * math.pi * 24.0)
    for x in range(w):
        nx = x / w
        dx = math.cos(nx * math.pi * 32.0) * 0.35 + 0.15 * math.sin(ny * math.pi * 24.0)
        dy = sy32 + sy24 * math.cos(nx * math.pi * 24.0)
        nr = int(max(0, min(255, 128 + dx * 110)))
        ng = int(max(0, min(255, 128 + dy * 110)))
        idx = x * 3
        row[idx], row[idx + 1], row[idx + 2] = nr, ng, 235
    return bytes(row)


def mr_4k_row(y: int, w: int, h: int) -> bytes:
    row = bytearray(w * 3)
    ny = y / h
    cy20 = math.cos(ny * math.pi * 20.0)
    for x in range(w):
        nx = x / w
        pattern = 0.5 + 0.5 * math.sin(nx * math.pi * 20.0) * cy20
        ao = int(max(90, min(255, 160 + pattern * 85)))
        rough = int(max(55, min(245, 185 - pattern * 95)))
        metal = int(max(20, min(235, 55 + (1.0 - pattern) * 165)))
        idx = x * 3
        row[idx], row[idx + 1], row[idx + 2] = ao, rough, metal
    return bytes(row)


class Part29Builder:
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


def save_glb(m: Part29Builder, out_path: Path, name: str, metallic: float = 0.65, roughness: float = 0.34):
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
        "asset": {"version": "2.0", "generator": "WAFA_Part29_4K_Turret"},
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


def build_remote_turret_v2(path: Path):
    m = Part29Builder()
    base = (0.16, 0.17, 0.18)
    armor = (0.24, 0.27, 0.22)
    crimson = (0.85, 0.03, 0.15)
    m.box(0.0, 0.25, 0.0, 1.30, 0.50, 1.30, base)
    m.box(0.0, 0.78, 0.0, 0.92, 0.56, 0.96, armor)
    m.box(-0.24, 0.82, 0.68, 0.09, 0.09, 0.72, base)
    m.box(0.24, 0.82, 0.68, 0.09, 0.09, 0.72, base)
    m.box(0.0, 1.12, 0.35, 0.28, 0.10, 0.14, crimson)
    save_glb(m, path, "WAFA_Prop_RemoteTurretV2", metallic=0.72, roughness=0.32)


def build_combat_detail_profile():
    profile = {
        "game": "WAFA",
        "texture_tier": "4K_4096x4096",
        "combat_details": {
            "hit_stop_ms": 18,
            "armor_crack_threshold": 25.0,
            "headshot_multiplier": 2.15,
            "limb_multiplier": 0.78,
        },
        "motion_blend": {
            "locomotion_blend_sec": 0.14,
            "aim_blend_sec": 0.12,
            "turn_in_place_deg": 45.0,
        },
    }
    out = BASE_DIR / "Combat_Details/ultra_combat_and_motion_4k.json"
    out.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def main():
    a_path = BASE_DIR / "Textures_4K/WAFA_Albedo_4K.png"
    n_path = BASE_DIR / "Textures_4K/WAFA_Normal_4K.png"
    m_path = BASE_DIR / "Textures_4K/WAFA_MetallicRoughness_4K.png"
    write_png_rgb_stream(a_path, 4096, 4096, albedo_4k_row)
    print("[OK] Albedo 4K done")
    write_png_rgb_stream(n_path, 4096, 4096, normal_4k_row)
    print("[OK] Normal 4K done")
    write_png_rgb_stream(m_path, 4096, 4096, mr_4k_row)
    print("[OK] MetallicRoughness 4K done")

    turret_path = BASE_DIR / "Combat_Details/WAFA_Prop_RemoteTurretV2.glb"
    build_remote_turret_v2(turret_path)
    cfg_path = build_combat_detail_profile()

    manifest = {
        "package_name": "WAFA_Assets_Part29",
        "version": "2.9.0-4k-ultra",
        "game": "WAFA",
        "description_ar": "خامات 4K بدقة 4096x4096 للـ Albedo وNormal وMetallicRoughness مع برج دفاعي وتفاصيل قتالية وحركية متقدمة.",
        "dependencies": [f"WAFA_Assets_Part{i:02d}" for i in range(1, 29)],
        "files": [
            "Textures_4K/WAFA_Albedo_4K.png",
            "Textures_4K/WAFA_Normal_4K.png",
            "Textures_4K/WAFA_MetallicRoughness_4K.png",
            "Combat_Details/WAFA_Prop_RemoteTurretV2.glb",
            "Combat_Details/ultra_combat_and_motion_4k.json",
            "Tools/build_part29_4k_and_combat.py",
            "README_AR.md",
        ],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 29 — خامات 4K وتفاصيل القتال والحركة المتقدمة\n\nيضيف هذا الجزء خامات 4K بدقة 4096x4096 ومجسم برج دفاعي وتفاصيل قتالية وحركية متقدمة.\n",
        encoding="utf-8",
    )
    print(f"[OK] Part 29 built {turret_path.name} and {cfg_path.name}")


if __name__ == "__main__":
    main()
