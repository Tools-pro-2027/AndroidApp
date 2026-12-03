import json
import math
import struct
import zlib
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class RiggedMeshBuilder:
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

    def limb(self, cx, cy, cz, sx, sy, sz, col):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        f0, f1, f2, f3 = (cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz), (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz)
        b0, b1, b2, b3 = (cx + hx, cy - hy, cz - hz), (cx - hx, cy - hy, cz - hz), (cx - hx, cy + hy, cz - hz), (cx + hx, cy + hy, cz - hz)
        self.tri(f0, f1, f2, (0, 0), (1, 0), (1, 1), col)
        self.tri(f0, f2, f3, (0, 0), (1, 1), (0, 1), col)
        self.tri(b0, b1, b2, (0, 0), (1, 0), (1, 1), col)
        self.tri(b0, b2, b3, (0, 0), (1, 1), (0, 1), col)

        t0, t1, t2, t3 = (cx - hx, cy + hy, cz + hz), (cx + hx, cy + hy, cz + hz), (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz)
        d0, d1, d2, d3 = (cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz + hz), (cx - hx, cy - hy, cz + hz)
        self.tri(t0, t1, t2, (0, 0), (1, 0), (1, 1), col)
        self.tri(t0, t2, t3, (0, 0), (1, 1), (0, 1), col)
        self.tri(d0, d1, d2, (0, 0), (1, 0), (1, 1), col)
        self.tri(d0, d2, d3, (0, 0), (1, 1), (0, 1), col)

        r0, r1, r2, r3 = (cx + hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz - hz), (cx + hx, cy + hy, cz - hz), (cx + hx, cy + hy, cz + hz)
        l0, l1, l2, l3 = (cx - hx, cy - hy, cz - hz), (cx - hx, cy - hy, cz + hz), (cx - hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz - hz)
        self.tri(r0, r1, r2, (0, 0), (1, 0), (1, 1), col)
        self.tri(r0, r2, r3, (0, 0), (1, 1), (0, 1), col)
        self.tri(l0, l1, l2, (0, 0), (1, 0), (1, 1), col)
        self.tri(l0, l2, l3, (0, 0), (1, 1), (0, 1), col)


def save_glb(m: RiggedMeshBuilder, out_path: Path, name: str, metallic: float = 0.15, roughness: float = 0.68):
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
        "asset": {"version": "2.0", "generator": "WAFA_Part17_RiggedOperative"},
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


def build_tactical_operative(path: Path):
    m = RiggedMeshBuilder()
    skin = (0.76, 0.56, 0.43)
    suit = (0.21, 0.25, 0.19)
    vest = (0.14, 0.15, 0.14)
    crimson = (0.84, 0.03, 0.15)

    # ساقان وقدمان
    m.limb(-0.14, 0.45, 0.0, 0.16, 0.88, 0.18, suit)
    m.limb(0.14, 0.45, 0.0, 0.16, 0.88, 0.18, suit)
    # الجذع والسترة التكتيكية
    m.limb(0.0, 1.18, 0.0, 0.46, 0.62, 0.26, suit)
    m.limb(0.0, 1.22, 0.01, 0.50, 0.44, 0.30, vest)
    # شارة WAFA الحمراء على الكتف/الصدر
    m.limb(0.0, 1.32, 0.17, 0.18, 0.07, 0.04, crimson)
    # الذراعان
    m.limb(-0.33, 1.16, 0.05, 0.13, 0.56, 0.14, suit)
    m.limb(0.33, 1.16, 0.12, 0.13, 0.56, 0.14, suit)
    # الرأس والخوذة
    m.limb(0.0, 1.62, 0.02, 0.22, 0.24, 0.22, skin)
    m.limb(0.0, 1.67, 0.01, 0.26, 0.20, 0.27, vest)
    # حقيبة الظهر التكتيكية
    m.limb(0.0, 1.22, -0.22, 0.36, 0.46, 0.18, vest)

    save_glb(m, path, "WAFA_Character_TacticalOperative")


def build_motion_clips():
    clips = {}
    for name, freq, amp in [("sprint_cycle", 6.5, 0.55), ("aim_strafe", 3.2, 0.18), ("jump_vault", 2.0, 0.45)]:
        frames = []
        steps = 16
        for i in range(steps):
            t = i / steps
            phase = t * 2.0 * math.pi * (freq / 3.0)
            frames.append({
                "t": round(t, 3),
                "pelvis_bob_y": round(abs(math.sin(phase)) * 0.08 * amp, 4),
                "left_leg_pitch_deg": round(math.sin(phase) * 38.0 * amp, 2),
                "right_leg_pitch_deg": round(-math.sin(phase) * 38.0 * amp, 2),
                "weapon_recoil_z": round(-max(0.0, math.sin(phase * 2.0)) * 0.06, 4),
            })
        clips[name] = frames

    out_json = BASE_DIR / "Animations_Clip/tactical_animation_clips.json"
    out_json.write_text(json.dumps({"game": "WAFA", "clips": clips}, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_json


def main():
    char_path = BASE_DIR / "Characters_Rigged/WAFA_Character_TacticalOperative.glb"
    build_tactical_operative(char_path)
    motion_path = build_motion_clips()

    manifest = {
        "package_name": "WAFA_Assets_Part17",
        "version": "1.7.0-motion",
        "game": "WAFA",
        "description_ar": "مجسم مقاتل تكتيكي مفصل متعدد الأجزاء وملف إطارات حركة متسلسلة للركض والتصويب والقفز.",
        "dependencies": [f"WAFA_Assets_Part{i:02d}" for i in range(1, 17)],
        "files": [
            "Characters_Rigged/WAFA_Character_TacticalOperative.glb",
            "Animations_Clip/tactical_animation_clips.json",
            "Tools/build_character_and_motion.py",
            "README_AR.md",
        ],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 17 — مجسم المقاتل التكتيكي وإطارات الحركة\n\nيضيف هذا الجزء مجسم مقاتل مفصل متعدد الأجزاء مع إطارات حركة للركض والتصويب والقفز.\n",
        encoding="utf-8",
    )
    print(f"[OK] Part 17 generated {char_path.name} ({char_path.stat().st_size} bytes) and {motion_path.name}")


if __name__ == "__main__":
    main()
