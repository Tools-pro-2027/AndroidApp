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


def gen_mountain_rock_row(y: int, w: int, h: int) -> bytes:
    row = bytearray(w * 3)
    ny = y / h
    for x in range(w):
        nx = x / w
        ridge = abs(math.sin(nx * math.pi * 10.0 + 0.6 * math.cos(ny * math.pi * 10.0)))
        cracks = ((x * 1103515245 + y * 12345) >> 20) & 31
        val = 0.35 + 0.45 * ridge + (cracks / 64.0)
        r = max(35, min(145, int(68 + val * 62)))
        g = max(35, min(140, int(66 + val * 58)))
        b = max(35, min(135, int(64 + val * 55)))
        idx = x * 3
        row[idx], row[idx + 1], row[idx + 2] = r, g, b
    return bytes(row)


def gen_beach_sand_row(y: int, w: int, h: int) -> bytes:
    row = bytearray(w * 3)
    ny = y / h
    for x in range(w):
        nx = x / w
        ripple = 0.5 + 0.5 * math.sin((nx * 18.0 + ny * 8.0) * math.pi)
        grain = ((x * 48271 ^ y * 69621) & 15) - 7
        r = max(120, min(235, int(192 + ripple * 24 + grain)))
        g = max(105, min(215, int(174 + ripple * 22 + grain)))
        b = max(75, min(175, int(128 + ripple * 18 + grain)))
        idx = x * 3
        row[idx], row[idx + 1], row[idx + 2] = r, g, b
    return bytes(row)


def gen_fabric_roughness_row(y: int, w: int, h: int) -> bytes:
    row = bytearray(w * 3)
    for x in range(w):
        weave = 0.78 + 0.16 * math.sin((x / w) * math.pi * 64.0) * math.sin((y / h) * math.pi * 64.0)
        v = max(140, min(250, int(weave * 255)))
        idx = x * 3
        row[idx], row[idx + 1], row[idx + 2] = v, v, v
    return bytes(row)


def main() -> None:
    jobs = [
        ("Textures_2K/WAFA_Mountain_Rock_Albedo_2K.png", 2048, 2048, gen_mountain_rock_row),
        ("Textures_2K/WAFA_Beach_Sand_Albedo_2K.png", 2048, 2048, gen_beach_sand_row),
        ("Textures_2K/WAFA_Tactical_Fabric_Roughness_2K.png", 2048, 2048, gen_fabric_roughness_row),
    ]
    files = []
    for rel, w, h, fn in jobs:
        p = BASE_DIR / rel
        write_png_rgb_fast(p, w, h, fn)
        files.append(rel)
        print(f"[OK] Generated {rel} ({p.stat().st_size} bytes)")

    manifest = {
        "package_name": "WAFA_Assets_Part12",
        "version": "1.2.0-beta",
        "game": "WAFA",
        "description_ar": "خامات 2K إضافية للصخور والرمال وخشونة الأقمشة التكتيكية مع مشغل دورة المباراة المحلية.",
        "dependencies": [f"WAFA_Assets_Part{i:02d}" for i in range(1, 12)],
        "files": files + ["Gameplay_Loop/local_match_runner.py", "Tools/generate_more_2k_textures.py", "README_AR.md"],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 12 — خامات إضافية ودورة اللعب المحلية\n\n- خامات 2048×2048 للصخور الجبلية، الشاطئ الرملي، وخشونة الأقمشة.\n- سكربت `local_match_runner.py` لربط الخزانة والغرفة والدائرة الآمنة والفوز والخسارة.\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
