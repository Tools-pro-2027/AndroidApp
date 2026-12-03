import json
import math
import struct
import zlib
from pathlib import Path

PROJECT_ROOT = Path.home() / "WAFA_Project"
BASE_DIR = Path(__file__).resolve().parent.parent


def write_png_rgb_fast(path: Path, width: int, height: int, row_fn) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw.extend(row_fn(y, width, height))

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=4)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


def gen_metallic_roughness_row(y: int, w: int, h: int) -> bytes:
    """قناة R للـ AO، قناة G للـ Roughness، قناة B للـ Metallic وفق معيار glTF."""
    row = bytearray(w * 3)
    ny = y / h
    for x in range(w):
        nx = x / w
        plate = 0.5 + 0.5 * math.sin(nx * math.pi * 12.0) * math.cos(ny * math.pi * 12.0)
        ao = int(max(95, min(255, 165 + plate * 80)))
        rough = int(max(65, min(245, 190 - plate * 85)))
        metal = int(max(15, min(230, 45 + (1.0 - plate) * 160)))
        idx = x * 3
        row[idx], row[idx + 1], row[idx + 2] = ao, rough, metal
    return bytes(row)


def gen_height_2k_row(y: int, w: int, h: int) -> bytes:
    row = bytearray(w * 3)
    ny = y / h
    for x in range(w):
        nx = x / w
        wave = (
            0.45 * math.sin(nx * math.pi * 14.0 + math.cos(ny * math.pi * 14.0))
            + 0.30 * math.cos((nx - ny) * math.pi * 24.0)
            + 0.25 * (((x * 1664525 + y * 1013904223) >> 24) & 15) / 15.0
        )
        v = max(0, min(255, int((0.5 + 0.5 * wave) * 255)))
        idx = x * 3
        row[idx], row[idx + 1], row[idx + 2] = v, v, v
    return bytes(row)


class DetailedMesh:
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

    def part(self, cx, cy, cz, sx, sy, sz, col, bevel=0.04):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        # إطار مشطوف لإبراز انعكاس الضوء على الحواف
        ix = max(0.005, hx - bevel * sx)
        iy = max(0.005, hy - bevel * sy)
        iz = max(0.005, hz - bevel * sz)

        # الوجه الأمامي والخلفي
        f0, f1, f2, f3 = (cx - ix, cy - iy, cz + hz), (cx + ix, cy - iy, cz + hz), (cx + ix, cy + iy, cz + hz), (cx - ix, cy + iy, cz + hz)
        b0, b1, b2, b3 = (cx + ix, cy - iy, cz - hz), (cx - ix, cy - iy, cz - hz), (cx - ix, cy + iy, cz - hz), (cx + ix, cy + iy, cz - hz)
        self.tri(f0, f1, f2, (0, 0), (1, 0), (1, 1), col)
        self.tri(f0, f2, f3, (0, 0), (1, 1), (0, 1), col)
        self.tri(b0, b1, b2, (0, 0), (1, 0), (1, 1), col)
        self.tri(b0, b2, b3, (0, 0), (1, 1), (0, 1), col)

        # الوجه العلوي والسفلي
        t0, t1, t2, t3 = (cx - ix, cy + hy, cz + iz), (cx + ix, cy + hy, cz + iz), (cx + ix, cy + hy, cz - iz), (cx - ix, cy + hy, cz - iz)
        d0, d1, d2, d3 = (cx - ix, cy - hy, cz - iz), (cx + ix, cy - hy, cz - iz), (cx + ix, cy - hy, cz + iz), (cx - ix, cy - hy, cz + iz)
        self.tri(t0, t1, t2, (0, 0), (1, 0), (1, 1), col)
        self.tri(t0, t2, t3, (0, 0), (1, 1), (0, 1), col)
        self.tri(d0, d1, d2, (0, 0), (1, 0), (1, 1), col)
        self.tri(d0, d2, d3, (0, 0), (1, 1), (0, 1), col)

        # الجانبان الأيمن والأيسر
        r0, r1, r2, r3 = (cx + hx, cy - iy, cz + iz), (cx + hx, cy - iy, cz - iz), (cx + hx, cy + iy, cz - iz), (cx + hx, cy + iy, cz + iz)
        l0, l1, l2, l3 = (cx - hx, cy - iy, cz - iz), (cx - hx, cy - iy, cz + iz), (cx - hx, cy + iy, cz + iz), (cx - hx, cy + iy, cz - iz)
        self.tri(r0, r1, r2, (0, 0), (1, 0), (1, 1), col)
        self.tri(r0, r2, r3, (0, 0), (1, 1), (0, 1), col)
        self.tri(l0, l1, l2, (0, 0), (1, 0), (1, 1), col)
        self.tri(l0, l2, l3, (0, 0), (1, 1), (0, 1), col)


def save_glb(m: DetailedMesh, out_path: Path, name: str, metallic: float, roughness: float):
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
        "asset": {"version": "2.0", "generator": "WAFA_Part16_UltraRealistic"},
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


def build_tactical_bunker(path: Path):
    m = DetailedMesh()
    wall = (0.34, 0.36, 0.32)
    trim = (0.16, 0.17, 0.16)
    crimson = (0.82, 0.03, 0.15)
    # قاعدة وطابق أول وطابق ثانٍ مع دعامات وإضاءة حمراء مميزة
    m.part(0.0, 0.25, 0.0, 12.0, 0.5, 10.0, trim)
    m.part(0.0, 2.0, 0.0, 10.4, 3.0, 8.4, wall)
    m.part(0.0, 5.0, -0.6, 8.6, 2.8, 6.8, wall)
    for sx in (-5.1, 5.1):
        for sz in (-4.1, 4.1):
            m.part(sx, 3.2, sz, 0.65, 6.2, 0.65, trim)
    # شريط هوية أحمر أعلى المبنى
    m.part(0.0, 6.55, 2.85, 7.2, 0.28, 0.22, crimson)
    save_glb(m, path, "WAFA_Building_TacticalBunker", metallic=0.25, roughness=0.62)


def build_recon_armored(path: Path):
    m = DetailedMesh()
    hull = (0.20, 0.24, 0.20)
    armor = (0.13, 0.14, 0.14)
    crimson = (0.85, 0.04, 0.16)
    m.part(0.0, 0.95, 0.0, 2.35, 0.62, 5.2, hull)
    m.part(0.0, 1.55, 0.4, 2.10, 0.72, 2.1, armor)
    m.part(0.0, 1.45, -1.5, 2.22, 0.58, 1.8, hull)
    # مصد أمامي ودروع جانبية ولمسة حمراء تكتيكية
    m.part(0.0, 0.85, 2.72, 2.42, 0.42, 0.30, armor)
    m.part(0.0, 1.96, 0.4, 0.95, 0.12, 0.65, crimson)
    save_glb(m, path, "WAFA_Vehicle_ReconArmored", metallic=0.55, roughness=0.40)


def main():
    mr_path = BASE_DIR / "Textures_2K/WAFA_PBR_MetallicRoughness_2K.png"
    ht_path = BASE_DIR / "Textures_2K/WAFA_Terrain_Height_2K.png"
    write_png_rgb_fast(mr_path, 2048, 2048, gen_metallic_roughness_row)
    write_png_rgb_fast(ht_path, 2048, 2048, gen_height_2k_row)

    bunker_path = BASE_DIR / "Ultra_GLB/WAFA_Building_TacticalBunker.glb"
    armored_path = BASE_DIR / "Ultra_GLB/WAFA_Vehicle_ReconArmored.glb"
    build_tactical_bunker(bunker_path)
    build_recon_armored(armored_path)

    manifest = {
        "package_name": "WAFA_Assets_Part16",
        "version": "1.6.0-ultra",
        "game": "WAFA",
        "description_ar": "مبنى تكتيكي متعدد الطوابق وعربة مصفحة مطورة مع خامات 2K لـ MetallicRoughness وHeight لرفع الواقعية.",
        "dependencies": [f"WAFA_Assets_Part{i:02d}" for i in range(1, 16)],
        "files": [
            "Textures_2K/WAFA_PBR_MetallicRoughness_2K.png",
            "Textures_2K/WAFA_Terrain_Height_2K.png",
            "Ultra_GLB/WAFA_Building_TacticalBunker.glb",
            "Ultra_GLB/WAFA_Vehicle_ReconArmored.glb",
            "Tools/build_ultra_realistic_assets.py",
            "README_AR.md",
        ],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 16 — رفع الواقعية والمجسمات وخامات 2K الإضافية\n\nيضيف هذا الجزء مبنى تكتيكيًا متعدد الطوابق وعربة مصفحة مطورة وخامات 2K للـ MetallicRoughness وHeight.\n",
        encoding="utf-8",
    )
    print("[OK] Part 16 built successfully.")


if __name__ == "__main__":
    main()
