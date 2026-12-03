import json
import math
import struct
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class WardrobeMeshBuilder:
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


def save_glb(m: WardrobeMeshBuilder, out_path: Path, name: str, metallic: float = 0.25, roughness: float = 0.58):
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
        "asset": {"version": "2.0", "generator": "WAFA_Part30_Wardrobe2000Bones"},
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


def build_wardrobe_mannequin(path: Path):
    m = WardrobeMeshBuilder()
    jacket = (0.20, 0.24, 0.18)
    vest = (0.14, 0.15, 0.15)
    pants = (0.17, 0.19, 0.16)
    skin = (0.76, 0.56, 0.43)
    crimson = (0.85, 0.03, 0.15)
    boot = (0.11, 0.11, 0.12)

    m.box(-0.12, 0.45, 0.0, 0.15, 0.85, 0.16, pants)
    m.box(0.12, 0.45, 0.0, 0.15, 0.85, 0.16, pants)
    m.box(-0.12, 0.06, 0.03, 0.16, 0.12, 0.24, boot)
    m.box(0.12, 0.06, 0.03, 0.16, 0.12, 0.24, boot)
    m.box(0.0, 1.15, 0.0, 0.44, 0.58, 0.24, jacket)
    m.box(0.0, 1.18, 0.01, 0.47, 0.44, 0.27, vest)
    m.box(0.0, 1.38, 0.135, 0.22, 0.07, 0.03, crimson)
    m.box(-0.30, 1.12, 0.0, 0.12, 0.52, 0.12, jacket, rz=math.radians(8.0))
    m.box(0.30, 1.12, 0.0, 0.12, 0.52, 0.12, jacket, rz=math.radians(-8.0))
    m.box(0.0, 1.60, 0.0, 0.22, 0.24, 0.22, skin)
    m.box(0.0, 1.67, -0.01, 0.25, 0.16, 0.26, vest)
    save_glb(m, path, "WAFA_Character_WardrobePreset", metallic=0.22, roughness=0.58)


def generate_2000_bone_rig(bone_count: int = 2000):
    bones = []
    for i in range(bone_count):
        if i == 0:
            parent = -1
            group = "root_pelvis"
            pos = [0.0, 1.0, 0.0]
        elif i < 25:
            parent = i - 1
            group = "spine_and_neck"
            pos = [0.0, 1.0 + i * 0.032, 0.0]
        elif i < 325:
            parent = (i - 25) % 25
            group = "facial_and_head_micro"
            ang = i * 2.399963
            pos = [math.cos(ang) * 0.12, 1.62 + ((i % 9) - 4) * 0.02, math.sin(ang) * 0.12]
        elif i < 1125:
            parent = (i - 325) % 25
            group = "arms_hands_fingers"
            side = -1.0 if (i % 2 == 0) else 1.0
            pos = [side * (0.25 + (i % 12) * 0.04), 1.32 - ((i % 7) * 0.05), ((i % 5) - 2) * 0.025]
        elif i < 1625:
            parent = (i - 1125) % 25
            group = "legs_and_feet_ik"
            side = -1.0 if (i % 2 == 0) else 1.0
            pos = [side * 0.13, max(0.05, 0.88 - ((i % 16) * 0.052)), ((i % 4) - 1.5) * 0.04]
        else:
            parent = (i - 1625) % 25
            group = "wardrobe_cloth_gear_jiggle"
            ang = i * 0.6180339
            pos = [math.cos(ang) * 0.28, 0.55 + ((i % 18) * 0.065), math.sin(ang) * 0.22]

        bones.append({
            "id": i,
            "name": f"WAFA_Bone_{i:04d}_{group}",
            "parent": parent,
            "bind_pos": [round(v, 4) for v in pos],
        })

    rig_data = {
        "game": "WAFA",
        "bone_count": bone_count,
        "max_players_supported": 30,
        "full_weight_mode": True,
        "bones": bones,
    }
    out = BASE_DIR / "Rig_2000_Bones/wafa_2000_bone_skeleton.json"
    out.write_text(json.dumps(rig_data, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def generate_wardrobe_catalog():
    wardrobe = {
        "game": "WAFA",
        "max_players": 30,
        "presets_count": 6,
        "slots": ["headgear", "face_mask", "top_jacket", "tactical_vest", "pants", "boots", "backpack", "crimson_accent"],
        "loadouts": [
            {"id": "WAFA_LOADOUT_01", "name_ar": "قائد القرمزي", "headgear": "TacticalHelmetV2", "top_jacket": "CrimsonOpsJacket", "tactical_vest": "HeavyPlateV3", "backpack": "TacticalPackV2"},
            {"id": "WAFA_LOADOUT_02", "name_ar": "قناص الظل", "headgear": "ReconHood", "top_jacket": "GhillieSlate", "tactical_vest": "LightRig", "backpack": "SniperSling"},
            {"id": "WAFA_LOADOUT_03", "name_ar": "مقتحم الخطوط", "headgear": "AssaultVisor", "top_jacket": "BreacherArmor", "tactical_vest": "HeavyPlateV3", "backpack": "AmmoPack"},
            {"id": "WAFA_LOADOUT_04", "name_ar": "مسعف الميدان", "headgear": "MedicCap", "top_jacket": "FieldCoat", "tactical_vest": "UtilityVest", "backpack": "MedKitPack"},
            {"id": "WAFA_LOADOUT_05", "name_ar": "مستطلع السواحل", "headgear": "MarineHelmet", "top_jacket": "AmphibShell", "tactical_vest": "FloatRig", "backpack": "ReconPack"},
            {"id": "WAFA_LOADOUT_06", "name_ar": "نخبة الإنزال", "headgear": "ParatrooperHelm", "top_jacket": "JumpSuitV2", "tactical_vest": "DropHarness", "backpack": "ParachuteRig"},
        ],
    }
    out = BASE_DIR / "Character_Wardrobe/wafa_wardrobe_and_characters.json"
    out.write_text(json.dumps(wardrobe, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def main():
    char_p = BASE_DIR / "Character_Wardrobe/WAFA_Character_WardrobePreset.glb"
    build_wardrobe_mannequin(char_p)
    rig_p = generate_2000_bone_rig(2000)
    w_p = generate_wardrobe_catalog()

    manifest = {
        "package_name": "WAFA_Assets_Part30",
        "version": "3.0.0-wardrobe-2000bones",
        "game": "WAFA",
        "description_ar": "خزانة ملابس وشخصيات قابلة للتخصيص مع مزود هيكل عظمي حتى 2000 عظمة بكامل الوزن لحد 30 لاعبًا.",
        "dependencies": [f"WAFA_Assets_Part{i:02d}" for i in range(1, 30)],
        "files": [
            "Character_Wardrobe/WAFA_Character_WardrobePreset.glb",
            "Character_Wardrobe/wafa_wardrobe_and_characters.json",
            "Rig_2000_Bones/wafa_2000_bone_skeleton.json",
            "Tools/build_part30_wardrobe_and_2000bones.py",
            "README_AR.md",
        ],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 30 — الخزانة والشخصيات وهيكل 2000 عظمة\n\nيضيف هذا الجزء نموذج شخصية للخزانة، كتالوج أزياء ومعدات، ومزود هيكل عظمي حتى 2000 عظمة بكامل الوزن لحد 30 لاعبًا.\n",
        encoding="utf-8",
    )
    print(f"[OK] Part 30 built {char_p.name}, {w_p.name}, and {rig_p.name} (2000 bones)")


if __name__ == "__main__":
    main()
