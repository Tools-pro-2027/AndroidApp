import json
import math
import struct
import zlib
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def write_png_rgb_fast(path: Path, width: int, height: int, row_generator) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw.extend(row_generator(y, width, height))

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=4)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


def gen_asphalt_albedo_row(y: int, w: int, h: int) -> bytes:
    row = bytearray(w * 3)
    ny = y / h
    lane = 1 if (0.485 <= ny <= 0.515) else 0
    for x in range(w):
        nx = x / w
        grain = ((x * 73856093 ^ y * 19349663) & 31) - 15
        if lane and (int(nx * 16) % 2 == 0):
            r, g, b = 215 + grain, 185 + grain, 60
        else:
            base = 44 + grain + int(8 * math.sin(nx * 40.0) * math.cos(ny * 40.0))
            r = g = b = max(20, min(95, base))
        idx = x * 3
        row[idx] = r & 255
        row[idx + 1] = g & 255
        row[idx + 2] = b & 255
    return bytes(row)


def gen_asphalt_normal_row(y: int, w: int, h: int) -> bytes:
    row = bytearray(w * 3)
    for x in range(w):
        dx = ((x * 13 + y * 7) & 15) - 7
        dy = ((x * 5 + y * 19) & 15) - 7
        idx = x * 3
        row[idx] = (128 + dx * 2) & 255
        row[idx + 1] = (128 + dy * 2) & 255
        row[idx + 2] = 248
    return bytes(row)


def gen_military_concrete_row(y: int, w: int, h: int) -> bytes:
    row = bytearray(w * 3)
    ny = y / h
    seam_y = (y % 256) < 3
    for x in range(w):
        seam_x = (x % 512) < 3
        noise = ((x * 2654435761 ^ y * 2246822519) >> 24) & 31
        if seam_x or seam_y:
            r, g, b = 52, 56, 50
        else:
            camo = int(12 * math.sin((x / w) * 12.0 + math.cos((y / h) * 12.0)))
            r = max(40, min(140, 88 + noise // 2 + camo))
            g = max(45, min(150, 96 + noise // 2 + camo))
            b = max(38, min(130, 82 + noise // 2))
        idx = x * 3
        row[idx] = r
        row[idx + 1] = g
        row[idx + 2] = b
    return bytes(row)


class MeshBuilder:
    def __init__(self):
        self.pos = []
        self.norm = []
        self.col = []
        self.idx = []

    def quad(self, p0, p1, p2, p3, c):
        b = len(self.pos)
        ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        n = (nx / ln, ny / ln, nz / ln)
        for p in (p0, p1, p2, p3):
            self.pos.append(p)
            self.norm.append(n)
            self.col.append(c)
        self.idx.extend([b, b + 1, b + 2, b, b + 2, b + 3])

    def box(self, cx, cy, cz, sx, sy, sz, c):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        v = [
            (cx - hx, cy - hy, cz - hz),
            (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy + hy, cz - hz),
            (cx - hx, cy + hy, cz - hz),
            (cx - hx, cy - hy, cz + hz),
            (cx + hx, cy - hy, cz + hz),
            (cx + hx, cy + hy, cz + hz),
            (cx - hx, cy + hy, cz + hz),
        ]
        self.quad(v[4], v[5], v[6], v[7], c)
        self.quad(v[1], v[0], v[3], v[2], c)
        self.quad(v[5], v[1], v[2], v[6], c)
        self.quad(v[0], v[4], v[7], v[3], c)
        self.quad(v[7], v[6], v[2], v[3], c)
        self.quad(v[0], v[1], v[5], v[4], c)


def export_glb(b: MeshBuilder, out_path: Path, name: str) -> None:
    p_bin, n_bin, c_bin, i_bin = bytearray(), bytearray(), bytearray(), bytearray()
    mn, mx = [1e9, 1e9, 1e9], [-1e9, -1e9, -1e9]
    for p, n, c in zip(b.pos, b.norm, b.col):
        for i in range(3):
            mn[i] = min(mn[i], p[i])
            mx[i] = max(mx[i], p[i])
        p_bin.extend(struct.pack("<3f", *p))
        n_bin.extend(struct.pack("<3f", *n))
        c_bin.extend(struct.pack("<3f", *c))
    for k in b.idx:
        i_bin.extend(struct.pack("<I", k))

    blob = p_bin + n_bin + c_bin + i_bin
    while len(blob) % 4 != 0:
        blob.append(0)

    gltf = {
        "asset": {"version": "2.0", "generator": "WAFA_Part11_HighDetail"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": name}],
        "meshes": [{"name": name, "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "COLOR_0": 2}, "indices": 3, "material": 0}]}],
        "materials": [{"name": f"{name}_Mat", "pbrMetallicRoughness": {"metallicFactor": 0.2, "roughnessFactor": 0.65}}],
        "buffers": [{"byteLength": len(blob)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": len(p_bin), "target": 34962},
            {"buffer": 0, "byteOffset": len(p_bin), "byteLength": len(n_bin), "target": 34962},
            {"buffer": 0, "byteOffset": len(p_bin) + len(n_bin), "byteLength": len(c_bin), "target": 34962},
            {"buffer": 0, "byteOffset": len(p_bin) + len(n_bin) + len(c_bin), "byteLength": len(i_bin), "target": 34963},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(b.pos), "type": "VEC3", "min": mn, "max": mx},
            {"bufferView": 1, "componentType": 5126, "count": len(b.pos), "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": len(b.pos), "type": "VEC3"},
            {"bufferView": 3, "componentType": 5125, "count": len(b.idx), "type": "SCALAR"},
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


def build_pine_tree(path: Path) -> None:
    b = MeshBuilder()
    b.box(0.0, 2.2, 0.0, 0.55, 4.4, 0.55, (0.32, 0.21, 0.12))
    b.box(0.0, 4.8, 0.0, 3.4, 1.8, 3.4, (0.12, 0.30, 0.14))
    b.box(0.0, 6.4, 0.0, 2.5, 1.7, 2.5, (0.15, 0.35, 0.16))
    b.box(0.0, 7.9, 0.0, 1.5, 1.5, 1.5, (0.18, 0.40, 0.19))
    export_glb(b, path, "WAFA_Env_PineTree")


def build_boulder_cluster(path: Path) -> None:
    b = MeshBuilder()
    b.box(0.0, 0.9, 0.0, 2.8, 1.8, 2.4, (0.42, 0.41, 0.39))
    b.box(1.3, 0.6, 0.7, 1.6, 1.2, 1.5, (0.36, 0.35, 0.34))
    b.box(-1.1, 0.5, -0.6, 1.4, 1.0, 1.3, (0.46, 0.45, 0.43))
    export_glb(b, path, "WAFA_Env_BoulderCluster")


def build_visor_helmet(path: Path) -> None:
    b = MeshBuilder()
    b.box(0.0, 0.08, 0.0, 0.25, 0.19, 0.27, (0.14, 0.14, 0.16))
    # قناع/عدسة حمراء داكنة متوافقة مع هوية WAFA
    b.box(0.0, 0.06, 0.14, 0.21, 0.08, 0.03, (0.78, 0.04, 0.14))
    export_glb(b, path, "WAFA_Wardrobe_CrimsonVisorHelmet")


def main() -> None:
    generated = []
    tex_jobs = [
        ("Textures_2K/WAFA_Road_Asphalt_Albedo_2K.png", 2048, 2048, gen_asphalt_albedo_row),
        ("Textures_2K/WAFA_Road_Asphalt_Normal_2K.png", 2048, 2048, gen_asphalt_normal_row),
        ("Textures_2K/WAFA_Military_Concrete_Albedo_2K.png", 2048, 2048, gen_military_concrete_row),
    ]
    for rel, w, h, fn in tex_jobs:
        p = BASE_DIR / rel
        write_png_rgb_fast(p, w, h, fn)
        generated.append(rel)
        print(f"[OK] Generated 2K Texture: {rel} ({p.stat().st_size} bytes)")

    model_jobs = [
        ("Environment_Models/WAFA_Env_PineTree.glb", build_pine_tree),
        ("Environment_Models/WAFA_Env_BoulderCluster.glb", build_boulder_cluster),
        ("Wardrobe_Models/WAFA_Wardrobe_CrimsonVisorHelmet.glb", build_visor_helmet),
    ]
    for rel, fn in model_jobs:
        p = BASE_DIR / rel
        fn(p)
        generated.append(rel)
        print(f"[OK] Generated Model: {rel} ({p.stat().st_size} bytes)")

    manifest = {
        "package_name": "WAFA_Assets_Part11",
        "version": "1.1.0-beta",
        "game": "WAFA",
        "description_ar": "خامات 2K (Albedo/Normal) للطرق والمباني العسكرية، مجسمات غابات وصخور وخوذة حمراء، ونظام واجهة القوائم والخزانة والشعار الافتتاحي.",
        "dependencies": [f"WAFA_Assets_Part{i:02d}" for i in range(1, 11)],
        "files": generated + [
            "Game_UI_Systems/wafa_ui_wardrobe_engine.py",
            "Tools/build_high_detail_assets.py",
            "README_AR.md",
        ],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 11 — خامات 2K ومجسمات البيئة ومحرك الواجهة والخزانة\n\n- خامات 2048×2048 حقيقية للأسفلت والخرسانة العسكرية.\n- مجسمات أشجار وصخور وخوذة قتالية حمراء.\n- محرك إدارة الشعار الافتتاحي الأحمر والخزانة وتركيب القطع وحفظ التجهيز.\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
