import json
import math
import struct
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
WORLD_DIR = BASE_DIR / "World"

class MeshBuilder:
    def __init__(self):
        self.positions = []
        self.normals = []
        self.colors = []
        self.indices = []

    def add_quad(self, p0, p1, p2, p3, color):
        base = len(self.positions)
        ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        ln = math.sqrt(nx*nx + ny*ny + nz*nz) or 1.0
        n = (nx / ln, ny / ln, nz / ln)
        for p in (p0, p1, p2, p3):
            self.positions.append(p)
            self.normals.append(n)
            self.colors.append(color)
        self.indices.extend([base, base + 1, base + 2, base, base + 2, base + 3])

    def add_box(self, cx, cy, cz, sx, sy, sz, color):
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
        self.add_quad(v[4], v[5], v[6], v[7], color)  # +Z
        self.add_quad(v[1], v[0], v[3], v[2], color)  # -Z
        self.add_quad(v[5], v[1], v[2], v[6], color)  # +X
        self.add_quad(v[0], v[4], v[7], v[3], color)  # -X
        self.add_quad(v[7], v[6], v[2], v[3], color)  # +Y
        self.add_quad(v[0], v[1], v[5], v[4], color)  # -Y

    def add_enterable_building(self, cx, base_y, cz, w, h, d, wall_color):
        # مبنى مجوف بباب مفتوح وأرضية وسقف ليكون قابلاً للدخول في الاختبار
        t = 0.6  # سماكة الجدار
        door_w = 3.2
        side_w = max(1.5, (w - door_w) * 0.5)
        # الأرضية والسقف
        self.add_box(cx, base_y + 0.2, cz, w, 0.4, d, (0.35, 0.35, 0.37))
        self.add_box(cx, base_y + h - 0.2, cz, w + 0.4, 0.4, d + 0.4, (0.28, 0.28, 0.30))
        # الجدار الخلفي والجانبيان
        self.add_box(cx, base_y + h * 0.5, cz - d * 0.5 + t * 0.5, w, h, t, wall_color)
        self.add_box(cx - w * 0.5 + t * 0.5, base_y + h * 0.5, cz, t, h, d, wall_color)
        self.add_box(cx + w * 0.5 - t * 0.5, base_y + h * 0.5, cz, t, h, d, wall_color)
        # الجدار الأمامي بفتحة باب
        fz = cz + d * 0.5 - t * 0.5
        self.add_box(cx - (door_w * 0.5 + side_w * 0.5), base_y + h * 0.5, fz, side_w, h, t, wall_color)
        self.add_box(cx + (door_w * 0.5 + side_w * 0.5), base_y + h * 0.5, fz, side_w, h, t, wall_color)

def terrain_height(x: float, z: float) -> float:
    # ارتفاعات طبيعية للجزيرة (2400x2400) مع شاطئ منخفض وجبال في الشمال الغربي
    dist_center = math.hypot(x, z)
    island_mask = max(0.0, 1.0 - (dist_center / 1180.0) ** 2.4)
    base = 18.0 * island_mask
    # جبل في (-520, 620)
    m_dist = math.hypot(x + 520.0, z - 620.0)
    mountain = 135.0 * math.exp(-(m_dist / 340.0) ** 2)
    # تلال خفيفة
    undulation = 6.0 * math.sin(x * 0.006) * math.cos(z * 0.006) * island_mask
    h = base + mountain + undulation - 3.0
    return round(h, 2)

def export_glb(builder: MeshBuilder, out_path: Path) -> None:
    pos_bin = bytearray()
    norm_bin = bytearray()
    col_bin = bytearray()
    idx_bin = bytearray()

    min_p = [float("inf"), float("inf"), float("inf")]
    max_p = [float("-inf"), float("-inf"), float("-inf")]

    for p, n, c in zip(builder.positions, builder.normals, builder.colors):
        for i in range(3):
            if p[i] < min_p[i]: min_p[i] = p[i]
            if p[i] > max_p[i]: max_p[i] = p[i]
        pos_bin.extend(struct.pack("<3f", *p))
        norm_bin.extend(struct.pack("<3f", *n))
        col_bin.extend(struct.pack("<3f", *c))

    for idx in builder.indices:
        idx_bin.extend(struct.pack("<I", idx))

    bin_blob = pos_bin + norm_bin + col_bin + idx_bin
    while len(bin_blob) % 4 != 0:
        bin_blob.append(0)

    v_count = len(builder.positions)
    i_count = len(builder.indices)
    pos_len = len(pos_bin)
    norm_len = len(norm_bin)
    col_len = len(col_bin)
    idx_len = len(idx_bin)

    gltf = {
        "asset": {"version": "2.0", "generator": "WAFA_Part04_WorldBuilder"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": "WAFA_MainIsland_Blockout"}],
        "meshes": [{
            "name": "WAFA_MainIsland_Mesh",
            "primitives": [{
                "attributes": {"POSITION": 0, "NORMAL": 1, "COLOR_0": 2},
                "indices": 3,
                "material": 0
            }]
        }],
        "materials": [{
            "name": "WAFA_Terrain_VertexColor_Mat",
            "pbrMetallicRoughness": {"metallicFactor": 0.05, "roughnessFactor": 0.85}
        }],
        "buffers": [{"byteLength": len(bin_blob)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": pos_len, "target": 34962},
            {"buffer": 0, "byteOffset": pos_len, "byteLength": norm_len, "target": 34962},
            {"buffer": 0, "byteOffset": pos_len + norm_len, "byteLength": col_len, "target": 34962},
            {"buffer": 0, "byteOffset": pos_len + norm_len + col_len, "byteLength": idx_len, "target": 34963},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": v_count, "type": "VEC3", "min": min_p, "max": max_p},
            {"bufferView": 1, "componentType": 5126, "count": v_count, "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": v_count, "type": "VEC3"},
            {"bufferView": 3, "componentType": 5125, "count": i_count, "type": "SCALAR"},
        ],
    }

    json_bytes = bytearray(json.dumps(gltf, separators=(",", ":")).encode("utf-8"))
    while len(json_bytes) % 4 != 0:
        json_bytes.append(0x20)
    json_bytes = bytes(json_bytes)

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)
    header = struct.pack("<4sII", b"glTF", 2, total_len)
    json_chunk = struct.pack("<II", len(json_bytes), 0x4E4F534A) + json_bytes
    bin_chunk = struct.pack("<II", len(bin_blob), 0x004E4942) + bin_blob

    out_path.write_bytes(header + json_chunk + bin_chunk)

def main():
    mb = MeshBuilder()
    # 1. شبكة تضاريس الجزيرة 2400x2400 (خطوة 40 متر لأداء ممتاز على Android)
    grid_n = 60
    step = 2400.0 / grid_n
    start = -1200.0
    for gz in range(grid_n):
        for gx in range(grid_n):
            x0, z0 = start + gx * step, start + gz * step
            x1, z1 = x0 + step, z0 + step
            y00 = terrain_height(x0, z0)
            y10 = terrain_height(x1, z0)
            y11 = terrain_height(x1, z1)
            y01 = terrain_height(x0, z1)
            avg_y = (y00 + y10 + y11 + y01) * 0.25
            if avg_y < 0.0:
                col = (0.06, 0.25, 0.45)  # بحر
            elif avg_y < 3.5:
                col = (0.76, 0.70, 0.50)  # شاطئ رملي
            elif avg_y > 65.0:
                col = (0.42, 0.40, 0.38)  # صخور جبلية
            else:
                col = (0.20, 0.36, 0.18)  # عشب وغابات
            mb.add_quad((x0, y00, z0), (x0, y01, z1), (x1, y11, z1), (x1, y10, z0), col)

    # 2. المدينة المركزية (مبانٍ قابلة للدخول)
    for row in range(-2, 3):
        for col_i in range(-2, 3):
            if row == 0 and col_i == 0:
                continue
            bx, bz = row * 55.0, col_i * 55.0
            by = terrain_height(bx, bz)
            mb.add_enterable_building(bx, by, bz, 22.0, 9.0, 18.0, (0.62, 0.60, 0.58))

    # 3. القاعدة العسكرية (-680, -540)
    for i in range(6):
        bx = -760.0 + (i % 3) * 75.0
        bz = -600.0 + (i // 3) * 90.0
        by = terrain_height(bx, bz)
        mb.add_enterable_building(bx, by, bz, 28.0, 8.0, 16.0, (0.30, 0.34, 0.26))

    # 4. المنطقة الصناعية (640, -480)
    for i in range(6):
        bx = 560.0 + (i % 3) * 80.0
        bz = -540.0 + (i // 3) * 95.0
        by = terrain_height(bx, bz)
        mb.add_enterable_building(bx, by, bz, 32.0, 12.0, 20.0, (0.45, 0.48, 0.52))

    # 5. أبراج المراقبة في المرتفعات والحدود
    towers = [(-520.0, 620.0), (-380.0, 490.0), (-640.0, 510.0), (120.0, -780.0), (-140.0, -780.0), (480.0, 480.0)]
    for tx, tz in towers:
        ty = terrain_height(tx, tz)
        mb.add_box(tx, ty + 9.0, tz, 4.5, 18.0, 4.5, (0.38, 0.28, 0.20))
        mb.add_box(tx, ty + 19.0, tz, 7.0, 2.5, 7.0, (0.50, 0.38, 0.26))

    # 6. الجسور الساحلية والطرق الرئيسية
    for bx in (-180.0, 180.0):
        mb.add_box(bx, 2.5, -920.0, 14.0, 1.5, 190.0, (0.32, 0.32, 0.34))
    mb.add_box(0.0, 16.5, 0.0, 16.0, 0.6, 1500.0, (0.18, 0.18, 0.20))
    mb.add_box(0.0, 16.5, 0.0, 1500.0, 0.6, 16.0, (0.18, 0.18, 0.20))

    glb_path = WORLD_DIR / "WAFA_MainIsland_Blockout.glb"
    export_glb(mb, glb_path)
    print(f"[OK] Generated 3D GLB Map: {glb_path} ({glb_path.stat().st_size} bytes, {len(mb.indices)//3} triangles)")

if __name__ == "__main__":
    main()
