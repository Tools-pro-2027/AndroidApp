import json
import math
import struct
import zlib
from pathlib import Path

PROJECT_ROOT = Path.home() / "WAFA_Project"
BASE_DIR = Path(__file__).resolve().parent.parent
RENDERS_DIR = BASE_DIR / "Renders"


def read_glb_triangles(glb_path: Path):
    data = glb_path.read_bytes()
    if len(data) < 20 or data[:4] != b"glTF":
        return []
    json_len, json_type = struct.unpack("<II", data[12:20])
    if json_type != 0x4E4F534A:
        return []
    doc = json.loads(data[20 : 20 + json_len].decode("utf-8"))
    bin_offset = 20 + json_len
    if bin_offset + 8 > len(data):
        return []
    bin_len, bin_type = struct.unpack("<II", data[bin_offset : bin_offset + 8])
    if bin_type != 0x004E4942:
        return []
    blob = data[bin_offset + 8 : bin_offset + 8 + bin_len]

    accessors = doc.get("accessors", [])
    bviews = doc.get("bufferViews", [])
    meshes = doc.get("meshes", [])

    def get_accessor_data(acc_idx):
        acc = accessors[acc_idx]
        bv = bviews[acc["bufferView"]]
        offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        count = acc["count"]
        atype = acc["type"]
        ctype = acc["componentType"]
        if ctype == 5126:
            fmt, sz = "<f", 4
        elif ctype == 5125:
            fmt, sz = "<I", 4
        elif ctype == 5123:
            fmt, sz = "<H", 2
        else:
            return []
        dim = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[atype]
        stride = bv.get("byteStride", dim * sz)
        out = []
        for i in range(count):
            pos = offset + i * stride
            vals = struct.unpack_from("<" + str(dim) + fmt[1:], blob, pos)
            out.append(vals[0] if dim == 1 else vals)
        return out

    tris = []
    for m in meshes:
        for prim in m.get("primitives", []):
            attrs = prim.get("attributes", {})
            if "POSITION" not in attrs or "indices" not in prim:
                continue
            positions = get_accessor_data(attrs["POSITION"])
            colors = get_accessor_data(attrs["COLOR_0"]) if "COLOR_0" in attrs else None
            indices = get_accessor_data(prim["indices"])
            for i in range(0, len(indices) - 2, 3):
                i0, i1, i2 = indices[i], indices[i + 1], indices[i + 2]
                if max(i0, i1, i2) >= len(positions):
                    continue
                p0, p1, p2 = positions[i0], positions[i1], positions[i2]
                c0 = colors[i0] if colors and i0 < len(colors) else (0.75, 0.75, 0.78)
                c1 = colors[i1] if colors and i1 < len(colors) else c0
                c2 = colors[i2] if colors and i2 < len(colors) else c0
                avg_c = (
                    (c0[0] + c1[0] + c2[0]) / 3.0,
                    (c0[1] + c1[1] + c2[1]) / 3.0,
                    (c0[2] + c1[2] + c2[2]) / 3.0,
                )
                tris.append((p0, p1, p2, avg_c))
    return tris


def render_scene_png(tris, out_png: Path, width: int = 800, height: int = 450):
    if not tris:
        return
    # حساب مركز ونطاق المجسم لتمركز الكاميرا تلقائيًا
    xs = [p[0] for t in tris for p in t[:3]]
    ys = [p[1] for t in tris for p in t[:3]]
    zs = [p[2] for t in tris for p in t[:3]]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    cz = 0.5 * (min(zs) + max(zs))
    span = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs), 1.0)
    dist = span * 1.45

    # كاميرا بزاوية مائلة ثلاثية الأبعاد
    yaw = math.radians(38.0)
    pitch = math.radians(24.0)
    cam_x = cx + dist * math.cos(pitch) * math.sin(yaw)
    cam_y = cy + dist * math.sin(pitch)
    cam_z = cz + dist * math.cos(pitch) * math.cos(yaw)

    # متجهات الكاميرا
    fx, fy, fz = cx - cam_x, cy - cam_y, cz - cam_z
    fl = math.sqrt(fx * fx + fy * fy + fz * fz) or 1.0
    fx, fy, fz = fx / fl, fy / fl, fz / fl

    rx, ry, rz = fz * 0.0 - fy * 1.0, fx * 1.0 - fz * 0.0, fy * 0.0 - fx * 0.0
    rl = math.sqrt(rx * rx + ry * ry + rz * rz) or 1.0
    rx, ry, rz = rx / rl, ry / rl, rz / rl

    ux, uy, uz = ry * fz - rz * fy, rz * fx - rx * fz, rx * fy - ry * fx

    # اتجاه الإضاءة الشمسية
    lx, ly, lz = 0.55, 0.75, 0.35
    ll = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / ll, ly / ll, lz / ll

    # تحويل المثلثات إلى إحداثيات الشاشة
    projected = []
    fov = 600.0
    for p0, p1, p2, base_col in tris:
        # نورمال المثلث
        ux1, uy1, uz1 = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        vx1, vy1, vz1 = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx, ny, nz = uy1 * vz1 - uz1 * vy1, uz1 * vx1 - ux1 * vz1, ux1 * vy1 - uy1 * vx1
        nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        nx, ny, nz = nx / nl, ny / nl, nz / nl
        ndotl = max(0.22, abs(nx * lx + ny * ly + nz * lz))

        scr_pts = []
        valid = True
        for p in (p0, p1, p2):
            dx, dy, dz = p[0] - cam_x, p[1] - cam_y, p[2] - cam_z
            cam_rx = dx * rx + dy * ry + dz * rz
            cam_uy = dx * ux + dy * uy + dz * uz
            cam_fz = dx * fx + dy * fy + dz * fz
            if cam_fz <= 0.1:
                valid = False
                break
            sx = width * 0.5 + (cam_rx / cam_fz) * fov
            sy = height * 0.5 - (cam_uy / cam_fz) * fov
            scr_pts.append((sx, sy, cam_fz))
        if not valid:
            continue
        r = max(0, min(255, int(base_col[0] * ndotl * 255)))
        g = max(0, min(255, int(base_col[1] * ndotl * 255)))
        b = max(0, min(255, int(base_col[2] * ndotl * 255)))
        min_x = max(0, int(min(scr_pts[0][0], scr_pts[1][0], scr_pts[2][0])))
        max_x = min(width - 1, int(max(scr_pts[0][0], scr_pts[1][0], scr_pts[2][0])))
        min_y = max(0, int(min(scr_pts[0][1], scr_pts[1][1], scr_pts[2][1])))
        max_y = min(height - 1, int(max(scr_pts[0][1], scr_pts[1][1], scr_pts[2][1])))
        if min_x <= max_x and min_y <= max_y:
            projected.append((min_x, max_x, min_y, max_y, scr_pts, (r, g, b)))

    # ترتيب من الأبعد إلى الأقرب (Painter's algorithm سريع في Python)
    projected.sort(key=lambda item: max(item[4][0][2], item[4][1][2], item[4][2][2]), reverse=True)

    # تدرج خلفية داكنة متوافقة مع هوية WAFA
    fb = bytearray(width * height * 3)
    for y in range(height):
        t_bg = y / max(1, height - 1)
        bg_r = int(18 + 22 * (1.0 - t_bg))
        bg_g = int(16 + 14 * (1.0 - t_bg))
        bg_b = int(24 + 20 * (1.0 - t_bg))
        row_start = y * width * 3
        for x in range(width):
            idx = row_start + x * 3
            fb[idx], fb[idx + 1], fb[idx + 2] = bg_r, bg_g, bg_b

    for min_x, max_x, min_y, max_y, pts, col in projected:
        (x0, y0, _), (x1, y1, _), (x2, y2, _) = pts
        denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(denom) < 1e-6:
            continue
        cr, cg, cb = col
        for py in range(min_y, max_y + 1):
            yc = py + 0.5
            row_off = py * width * 3
            for px in range(min_x, max_x + 1):
                xc = px + 0.5
                w0 = ((y1 - y2) * (xc - x2) + (x2 - x1) * (yc - y2)) / denom
                w1 = ((y2 - y0) * (xc - x2) + (x0 - x2) * (yc - y2)) / denom
                w2 = 1.0 - w0 - w1
                if w0 >= -0.001 and w1 >= -0.001 and w2 >= -0.001:
                    idx = row_off + px * 3
                    fb[idx], fb[idx + 1], fb[idx + 2] = cr, cg, cb

    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw.extend(fb[y * width * 3 : (y + 1) * width * 3])

    def chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=4)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    out_png.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


def main():
    targets = [
        ("WAFA_Assets_Part04/World/WAFA_MainIsland_Blockout.glb", "Renders/preview_main_island.png"),
        ("WAFA_Assets_Part05/Vehicles/WAFA_Vehicle_Tactical4x4.glb", "Renders/preview_tactical_4x4.png"),
        ("WAFA_Assets_Part05/Weapons/WAFA_Weapon_AssaultRifle.glb", "Renders/preview_assault_rifle.png"),
        ("WAFA_Assets_Part14/HighPoly_GLB/WAFA_HighPoly_ReconSUV.glb", "Renders/preview_highpoly_suv.png"),
    ]
    rendered = []
    for glb_rel, png_rel in targets:
        glb_p = PROJECT_ROOT / glb_rel
        png_p = BASE_DIR / png_rel
        if glb_p.exists():
            tris = read_glb_triangles(glb_p)
            render_scene_png(tris, png_p)
            rendered.append(png_rel)
            print(f"[OK] Rendered {png_rel} from {glb_rel} ({len(tris)} tris -> {png_p.stat().st_size} bytes)")

    manifest = {
        "package_name": "WAFA_Assets_Part15",
        "version": "1.5.0-beta",
        "game": "WAFA",
        "description_ar": "صور معاينة ثلاثية الأبعاد مُولَّدة مباشرة من ملفات GLB لفحص الشكل والظلال قبل الدمج النهائي.",
        "dependencies": [f"WAFA_Assets_Part{i:02d}" for i in range(1, 15)],
        "files": rendered + ["Tools/render_glb_previews.py", "README_AR.md"],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 15 — معاينة بصرية لمجسمات GLB\n\nيستخرج هذا الجزء صور PNG من مجسمات GLB لاختبار الشكل والمنظور والظلال.\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
