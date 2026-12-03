import json
import math
import struct
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Builder:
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


def save_glb(b: Builder, out_path: Path, name: str, c_hex: str = None):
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

    pbr = {"metallicFactor": 0.3, "roughnessFactor": 0.6}
    if c_hex:
        pbr["baseColorFactor"] = c_hex

    gltf = {
        "asset": {"version": "2.0", "generator": "WAFA_Part08_Builder"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": name}],
        "meshes": [{"name": name, "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "COLOR_0": 2}, "indices": 3, "material": 0}]}],
        "materials": [{"name": f"{name}_Mat", "pbrMetallicRoughness": pbr}],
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


def make_loot_crate(path: Path):
    b = Builder()
    b.box(0.0, 0.35, 0.0, 1.1, 0.7, 0.8, (0.25, 0.30, 0.22))
    b.box(0.0, 0.36, 0.0, 1.14, 0.12, 0.84, (0.14, 0.15, 0.14))
    save_glb(b, path, "WAFA_Prop_LootCrate")


def make_tactical_scope(path: Path):
    b = Builder()
    b.box(0.0, 0.04, 0.0, 0.05, 0.05, 0.18, (0.12, 0.13, 0.14))
    b.box(0.0, 0.01, 0.0, 0.04, 0.03, 0.08, (0.22, 0.22, 0.24))
    save_glb(b, path, "WAFA_Gear_TacticalScope")


def make_watchtower_beacon(path: Path):
    b = Builder()
    b.box(0.0, 1.0, 0.0, 0.35, 2.0, 0.35, (0.35, 0.36, 0.38))
    # إضاءة حمراء مميزة لهوية WAFA
    b.box(0.0, 2.15, 0.0, 0.45, 0.35, 0.45, (0.85, 0.02, 0.16))
    save_glb(b, path, "WAFA_Prop_WatchtowerBeacon", c_hex=[0.85, 0.02, 0.16, 1.0])


def main():
    out_dir = BASE_DIR / "Wardrobe_Props"
    out_dir.mkdir(parents=True, exist_ok=True)
    items = [
        ("Wardrobe_Props/WAFA_Prop_LootCrate.glb", make_loot_crate),
        ("Wardrobe_Props/WAFA_Gear_TacticalScope.glb", make_tactical_scope),
        ("Wardrobe_Props/WAFA_Prop_WatchtowerBeacon.glb", make_watchtower_beacon),
    ]
    files = []
    for rel, fn in items:
        p = BASE_DIR / rel
        fn(p)
        files.append(rel)
        print(f"[OK] Generated {rel} ({p.stat().st_size} bytes)")

    manifest = {
        "package_name": "WAFA_Assets_Part08",
        "version": "0.8.0-alpha",
        "game": "WAFA",
        "description_ar": "محاكاة مباراة 50 لاعبًا على الشبكة المحلية واختبار الحزم ومجسمات إضافية للغنائم والمعدات والأبراج.",
        "dependencies": [f"WAFA_Assets_Part0{i}" for i in range(1, 8)],
        "files": files + ["Tests/sim_50_players_hotspot.py", "Tools/generate_wardrobe_and_map_props.py", "README_AR.md"],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 08 — محاكاة 50 لاعبًا وتوسيع الأصول\n\n- محاكاة مباراة 50 لاعبًا واختبار نقل الشبكة المحلية عبر UDP.\n- مجسمات إضافية لصناديق الغنائم، المنظار التكتيكي، ومنارة برج المراقبة.\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
