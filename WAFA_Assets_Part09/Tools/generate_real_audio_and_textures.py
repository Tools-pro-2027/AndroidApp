import json
import math
import random
import struct
import wave
import zlib
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def write_wav(path: Path, samples: list, sample_rate: int = 22050) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for s in samples:
            clamped = max(-1.0, min(1.0, s))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(frames))


def synth_gunshot(seed: int = 10, duration: float = 0.28, sr: int = 22050) -> list:
    rng = random.Random(seed)
    n = int(duration * sr)
    out = []
    lp = 0.0
    for i in range(n):
        t = i / sr
        env = math.exp(-16.0 * t)
        punch = math.sin(2.0 * math.pi * (135.0 * math.exp(-9.0 * t) + 35.0) * t)
        noise = rng.uniform(-1.0, 1.0)
        lp = 0.72 * lp + 0.28 * noise
        out.append((0.55 * punch + 0.65 * lp) * env)
    return out


def synth_footstep(seed: int = 20, duration: float = 0.14, sr: int = 22050) -> list:
    rng = random.Random(seed)
    n = int(duration * sr)
    out = []
    lp = 0.0
    for i in range(n):
        t = i / sr
        env = math.exp(-28.0 * t)
        thud = math.sin(2.0 * math.pi * 85.0 * t)
        gravel = rng.uniform(-1.0, 1.0)
        lp = 0.65 * lp + 0.35 * gravel
        out.append((0.45 * thud + 0.50 * lp) * env)
    return out


def synth_engine_loop(duration: float = 1.2, sr: int = 22050) -> list:
    n = int(duration * sr)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / sr
        rpm_hz = 48.0 + 12.0 * math.sin(2.0 * math.pi * 1.5 * t)
        phase += 2.0 * math.pi * rpm_hz / sr
        saw = 2.0 * ((phase / (2.0 * math.pi)) % 1.0) - 1.0
        sub = math.sin(phase * 0.5)
        out.append(0.32 * saw + 0.35 * sub)
    return out


def synth_zone_pulse(duration: float = 0.9, sr: int = 22050) -> list:
    n = int(duration * sr)
    out = []
    for i in range(n):
        t = i / sr
        env = math.sin(math.pi * min(1.0, t / duration)) ** 1.5
        tone = 0.6 * math.sin(2.0 * math.pi * 110.0 * t) + 0.4 * math.sin(2.0 * math.pi * 220.0 * t)
        out.append(0.45 * tone * env)
    return out


def write_png_rgba(path: Path, width: int, height: int, pixel_fn) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filter type 0
        for x in range(width):
            r, g, b, a = pixel_fn(x, y, width, height)
            raw.extend((r & 255, g & 255, b & 255, a & 255))

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=6)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    path.write_bytes(png)


def make_terrain_albedo(x: int, y: int, w: int, h: int):
    nx, ny = x / w, y / h
    v = math.sin(nx * math.pi * 16.0) * math.cos(ny * math.pi * 16.0)
    detail = math.sin((nx + ny) * math.pi * 32.0) * 0.5
    val = 0.5 + 0.25 * v + 0.15 * detail
    r = int(max(30, min(140, 52 + val * 65)))
    g = int(max(45, min(165, 86 + val * 75)))
    b = int(max(25, min(110, 42 + val * 45)))
    return (r, g, b, 255)


def make_terrain_roughness(x: int, y: int, w: int, h: int):
    nx, ny = x / w, y / h
    pat = 0.72 + 0.18 * math.sin(nx * math.pi * 20.0) * math.sin(ny * math.pi * 20.0)
    g = int(max(120, min(245, pat * 255)))
    return (g, g, g, 255)


def make_crimson_emblem_accent(x: int, y: int, w: int, h: int):
    cx, cy = (x - w * 0.5) / (w * 0.5), (y - h * 0.5) / (h * 0.5)
    dist = math.hypot(cx, cy)
    glow = max(0.0, 1.0 - dist)
    r = int(max(10, min(230, 12 + glow * 217)))
    g = int(max(0, min(35, 4 + glow * 12)))
    b = int(max(5, min(55, 8 + glow * 32)))
    return (r, g, b, 255)


def main() -> None:
    generated = []

    audio_items = [
        ("Audio/WAFA_SFX_AssaultRifle_Shot.wav", synth_gunshot(11, 0.28)),
        ("Audio/WAFA_SFX_SMG_Shot.wav", synth_gunshot(22, 0.19)),
        ("Audio/WAFA_SFX_Footstep_Terrain.wav", synth_footstep(33, 0.14)),
        ("Audio/WAFA_SFX_Vehicle_EngineLoop.wav", synth_engine_loop(1.2)),
        ("Audio/WAFA_SFX_SafeZone_Pulse.wav", synth_zone_pulse(0.9)),
    ]
    for rel, samples in audio_items:
        p = BASE_DIR / rel
        write_wav(p, samples)
        generated.append(rel)
        print(f"[OK] Generated {rel} ({p.stat().st_size} bytes)")

    tex_items = [
        ("Textures/WAFA_Terrain_GrassRock_Albedo_512.png", 512, 512, make_terrain_albedo),
        ("Textures/WAFA_Terrain_GrassRock_Roughness_512.png", 512, 512, make_terrain_roughness),
        ("Textures/WAFA_Crimson_Brand_Glow_512.png", 512, 512, make_crimson_emblem_accent),
    ]
    for rel, w, h, fn in tex_items:
        p = BASE_DIR / rel
        write_png_rgba(p, w, h, fn)
        generated.append(rel)
        print(f"[OK] Generated {rel} ({p.stat().st_size} bytes)")

    manifest = {
        "package_name": "WAFA_Assets_Part09",
        "version": "0.9.0-alpha",
        "game": "WAFA",
        "description_ar": "مؤثرات صوتية WAV حقيقية وخامات Albedo/Roughness وهوية حمراء متوافقة مع شعار WAFA.",
        "dependencies": [f"WAFA_Assets_Part0{i}" for i in range(1, 9)],
        "files": generated + ["Tools/generate_real_audio_and_textures.py", "README_AR.md"],
    }
    (BASE_DIR / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 09 — الأصوات والخامات\n\n- ملفات صوتية WAV حقيقية للأسلحة، الخطوات، المركبات، والدائرة الآمنة.\n- خامات Albedo وRoughness وإضاءة حمراء لهوية WAFA.\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
