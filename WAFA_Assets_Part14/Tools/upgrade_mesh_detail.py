import json
import math
import struct
import zlib
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = Path.home() / "WAFA_Project/Reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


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


def gen_ao_2k_row(y: int, w: int, h: int) -> bytes:
    row = bytearray(w * 3)
    ny = (y / h) * 2.0 - 1.0
    for x in range(w):
        nx = (x / w) * 2.0 - 1.0
        edge = max(abs(nx), abs(ny))
        crevice = 0.5 + 0.5 * math.sin((nx * 8.0 + ny * 6.0) * math.pi)
        ao = max(0.35, min(1.0, 1.0 - 0.35 * (edge ** 3) - 0.15 * (1.0 - crevice)))
        v = int(ao * 255)
        idx = x * 3
        row[idx], row[idx + 1], row[idx + 2] = v, v, v
    return bytes(row)


class SmoothMeshBuilder:
    """بناء مجسمات ذات إحداثيات UV وتقسيم أدق لتفاصيل أنعم."""

    def __init__(self):
        self.pos = []
        self.norm = []
        self.uv = []
        self.col = []
        self.idx = []

    def add_tri(self, p0, p1, p2, uv0, uv1, uv2, col):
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

    def add_subdivided_box(self, cx, cy, cz, sx, sy, sz, col, divs=3):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        # توليد شبكة فرعية على الوجه الأمامي والعلوي لإعطاء عمق وانحناء أدق
        for i in range(divs):
            u0, u1 = i / divs, (i + 1) / divs
            x0, x1 = -hx + u0 * sx, -hx + u1 * sx
            for j in range(divs):
                v0, v1 = j / divs, (j + 1) / divs
                y0, y1 = -hy + v0 * sy, -hy + v1 * sy
                # وجه أمامي مع انحناء طفيف نحو +Z
                curve_z = 0.04 * sx * math.sin(math.pi * ((u0 + u1) * 0.5)) * math.sin(math.pi * ((v0 + v1) * 0.5))
                p00 = (cx + x0, cy + y0, cz + hz + curve_z)
                p10 = (cx + x1, cy + y0, cz + hz + curve_z)
                p11 = (cx + x1, cy + y1, cz + hz + curve_z)
                p01 = (cx + x0, cy + y1, cz + hz + curve_z)
                self.add_tri(p00, p10, p11, (u0, v0), (u1, v0), (u1, v1), col)
                self.add_tri(p00, p11, p01, (u0, v0), (u1, v1), (u0, v1), col)

                # وجه خلفي
                q00 = (cx + x1, cy + y0, cz - hz)
                q10 = (cx + x0, cy + y0, cz - hz)
                q11 = (cx + x0, cy + y1, cz - hz)
                q01 = (cx + x1, cy + y1, cz - hz)
                self.add_tri(q00, q10, q11, (u0, v0), (u1, v0), (u1, v1), col)
                self.add_tri(q00, q11, q01, (u0, v0), (u1, v1), (u0, v1), col)

        # جوانب وأعلى وأسفل
        for i in range(divs):
            u0, u1 = i / divs, (i + 1) / divs
            x0, x1 = -hx + u0 * sx, -hx + u1 * sx
            for j in range(divs):
                v0, v1 = j / divs, (j + 1) / divs
                z0, z1 = -hz + v0 * sz, -hz + v1 * sz
                t00 = (cx + x0, cy + hy, cz + z0)
                t10 = (cx + x1, cy + hy, cz + z0)
                t11 = (cx + x1, cy + hy, cz + z1)
                t01 = (cx + x0, cy + hy, cz + z1)
                self.add_tri(t00, t11, t10, (u0, v0), (u1, v1), (u1, v0), col)
                self.add_tri(t00, t01, t11, (u0, v0), (u0, v1), (u1, v1), col)

                b00 = (cx + x0, cy - hy, cz + z1)
                b10 = (cx + x1, cy - hy, cz + z1)
                b11 = (cx + x1, cy - hy, cz + z0)
                b01 = (cx + x0, cy - hy, cz + z0)
                self.add_tri(b00, b10, b11, (u0, v0), (u1, v0), (u1, v1), col)
                self.add_tri(b00, b11, b01, (u0, v0), (u1, v1), (u0, v1), col)

        for i in range(divs):
            u0, u1 = i / divs, (i + 1) / divs
            z0, z1 = -hz + u0 * sz, -hz + u1 * sz
            for j in range(divs):
                v0, v1 = j / divs, (j + 1) / divs
                y0, y1 = -hy + v0 * sy, -hy + v1 * sy
                r00 = (cx + hx, cy + y0, cz + z1)
                r10 = (cx + hx, cy + y0, cz + z0)
                r11 = (cx + hx, cy + y1, cz + z0)
                r01 = (cx + hx, cy + y1, cz + z1)
                self.add_tri(r00, r10, r11, (u0, v0), (u1, v0), (u1, v1), col)
                self.add_tri(r00, r11, r01, (u0, v0), (u1, v1), (u0, v1), col)

                l00 = (cx - hx, cy + y0, cz + z0)
                l10 = (cx - hx, cy + y0, cz + z1)
                l11 = (cx - hx, cy + y1, cz + z1)
                l01 = (cx - hx, cy + y1, cz + z0)
                self.add_tri(l00, l10, l11, (u0, v0), (u1, v0), (u1, v1), col)
                self.add_tri(l00, l11, l01, (u0, v0), (u1, v1), (u0, v1), col)


def export_uv_glb(b: SmoothMeshBuilder, out_path: Path, name: str, metallic: float, roughness: float):
    p_b, n_b, uv_b, c_b, i_b = bytearray(), bytearray(), bytearray(), bytearray(), bytearray()
    mn, mx = [1e9, 1e9, 1e9], [-1e9, -1e9, -1e9]
    for p, n, u, c in zip(b.pos, b.norm, b.uv, b.col):
        for i in range(3):
            mn[i] = min(mn[i], p[i])
            mx[i] = max(mx[i], p[i])
        p_b.extend(struct.pack("<3f", *p))
        n_b.extend(struct.pack("<3f", *n))
        uv_b.extend(struct.pack("<2f", *u))
        c_b.extend(struct.pack("<3f", *c))
    for k in b.idx:
        i_b.extend(struct.pack("<I", k))

    blob = p_b + n_b + uv_b + c_b + i_b
    while len(blob) % 4 != 0:
        blob.append(0)

    o0 = 0
    o1 = o0 + len(p_b)
    o2 = o1 + len(n_b)
    o3 = o2 + len(uv_b)
    o4 = o3 + len(c_b)

    gltf = {
        "asset": {"version": "2.0", "generator": "WAFA_Part14_HighPolyUV"},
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
            "name": f"{name}_PBR",
            "pbrMetallicRoughness": {"metallicFactor": metallic, "roughnessFactor": roughness}
        }],
        "buffers": [{"byteLength": len(blob)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": o0, "byteLength": len(p_b), "target": 34962},
            {"buffer": 0, "byteOffset": o1, "byteLength": len(n_b), "target": 34962},
            {"buffer": 0, "byteOffset": o2, "byteLength": len(uv_b), "target": 34962},
            {"buffer": 0, "byteOffset": o3, "byteLength": len(c_b), "target": 34962},
            {"buffer": 0, "byteOffset": o4, "byteLength": len(i_b), "target": 34963},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(b.pos), "type": "VEC3", "min": mn, "max": mx},
            {"bufferView": 1, "componentType": 5126, "count": len(b.pos), "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": len(b.pos), "type": "VEC2"},
            {"bufferView": 3, "componentType": 5126, "count": len(b.pos), "type": "VEC3"},
            {"bufferView": 4, "componentType": 5125, "count": len(b.idx), "type": "SCALAR"},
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


def build_detailed_rifle(path: Path):
    b = SmoothMeshBuilder()
    b.add_subdivided_box(0.0, 0.08, 0.0, 0.065, 0.095, 0.44, (0.15, 0.16, 0.18), divs=4)
    b.add_subdivided_box(0.0, 0.09, 0.40, 0.032, 0.032, 0.38, (0.22, 0.23, 0.25), divs=3)
    b.add_subdivided_box(0.0, 0.07, -0.35, 0.058, 0.115, 0.28, (0.25, 0.22, 0.17), divs=3)
    b.add_subdivided_box(0.0, -0.05, 0.06, 0.048, 0.19, 0.085, (0.18, 0.18, 0.19), divs=3)
    b.add_subdivided_box(0.0, 0.155, 0.02, 0.048, 0.055, 0.15, (0.12, 0.12, 0.13), divs=3)
    export_uv_glb(b, path, "WAFA_HighPoly_AssaultRifle", metallic=0.75, roughness=0.32)


def build_detailed_recon_suv(path: Path):
    b = SmoothMeshBuilder()
    b.add_subdivided_box(0.0, 0.85, 0.0, 2.08, 0.56, 4.45, (0.26, 0.31, 0.22), divs=4)
    b.add_subdivided_box(0.0, 1.38, 0.35, 1.88, 0.64, 1.70, (0.24, 0.29, 0.20), divs=3)
    b.add_subdivided_box(0.0, 1.25, -1.25, 1.92, 0.46, 1.58, (0.14, 0.15, 0.14), divs=3)
    export_uv_glb(b, path, "WAFA_HighPoly_ReconSUV", metallic=0.40, roughness=0.48)


def main():
    ao_path = BASE_DIR / "Textures_2K/WAFA_AmbientOcclusion_2K.png"
    write_png_rgb_fast(ao_path, 2048, 2048, gen_ao_2k_row)

    rifle_path = BASE_DIR / "HighPoly_GLB/WAFA_HighPoly_AssaultRifle.glb"
    suv_path = BASE_DIR / "HighPoly_GLB/WAFA_HighPoly_ReconSUV.glb"
    build_detailed_rifle(rifle_path)
    build_detailed_recon_suv(suv_path)

    audit = {
        "game": "WAFA",
        "part": "Part 14",
        "generated_assets": [
            {"file": "Textures_2K/WAFA_AmbientOcclusion_2K.png", "bytes": ao_path.stat().st_size},
            {"file": "HighPoly_GLB/WAFA_HighPoly_AssaultRifle.glb", "bytes": rifle_path.stat().st_size},
            {"file": "HighPoly_GLB/WAFA_HighPoly_ReconSUV.glb", "bytes": suv_path.stat().st_size},
        ],
        "visual_gap_assessment_ar": "تمت إضافة إحداثيات UV وتقسيم أدق للمجسمات وخريطة Ambient Occlusion بدقة 2K؛ وللوصول لمستوى منافس حقيقي لألعاب الجوال الكبرى يلزم إضافة مجسمات بشخصيات ذات تفاصيل وجه/شعر/أطراف مفصلية، وخامات Normal/Roughness/Albedo متكاملة لكل أصل، وتجربة الرندر المباشر على شاشة الموبايل.",
    }
    (REPORTS_DIR / "visual_quality_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest = {
        "package_name": "WAFA_Assets_Part14",
        "version": "1.4.0-beta",
        "game": "WAFA",
        "description_ar": "مجسمات ذات تفاصيل أدق مع إحداثيات UV وخريطة Ambient Occlusion بدقة 2K وتقرير تقييم الجودة البصرية.",
        "dependencies": [f"WAFA_Assets_Part{i:02d}" for i in range(1, 14)],
        "files": [
            "Textures_2K/WAFA_AmbientOcclusion_2K.png",
            "HighPoly_GLB/WAFA_HighPoly_AssaultRifle.glb",
            "HighPoly_GLB/WAFA_HighPoly_ReconSUV.glb",
            "Tools/upgrade_mesh_detail.py",
            "README_AR.md",
        ],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 14 — رفع التفاصيل البصرية وإحداثيات UV وAmbient Occlusion\n\nيضيف هذا الجزء مجسمات مزودة بـ TEXCOORD_0 وتقسيم أدق وخريطة Ambient Occlusion بدقة 2K وتقرير تقييم الجودة البصرية.\n",
        encoding="utf-8",
    )
    print("[OK] Part 14 completed. Audit saved to ~/WAFA_Project/Reports/visual_quality_audit.json")


if __name__ == "__main__":
    main()
