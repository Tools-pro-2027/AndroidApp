import json
import struct
import zipfile
from pathlib import Path

search_roots = [Path.home() / "storage/downloads", Path.home(), Path.cwd()]
seen = set()
glb_reports = []

def parse_glb_json(data: bytes) -> dict:
    if len(data) < 20 or data[:4] != b"glTF":
        return {"valid_glb": False, "reason": "Invalid magic header"}
    magic, version, total_len = struct.unpack("<4sII", data[:12])
    chunk_len, chunk_type = struct.unpack("<II", data[12:20])
    if chunk_type != 0x4E4F534A:  # JSON
        return {"valid_glb": False, "reason": "First chunk is not JSON"}
    json_bytes = data[20 : 20 + chunk_len]
    doc = json.loads(json_bytes.decode("utf-8"))
    return {
        "valid_glb": True,
        "gltf_version": version,
        "byte_length": total_len,
        "meshes_count": len(doc.get("meshes", [])),
        "nodes_count": len(doc.get("nodes", [])),
        "skins_count": len(doc.get("skins", [])),
        "animations_count": len(doc.get("animations", [])),
        "materials_count": len(doc.get("materials", [])),
        "textures_count": len(doc.get("textures", [])),
        "mesh_names": [m.get("name", "unnamed") for m in doc.get("meshes", [])],
    }

for root in search_roots:
    if not root.exists():
        continue
    for zp in root.glob("WAFA_Assets_Part*.zip"):
        sig = (zp.name, zp.stat().st_size)
        if sig in seen:
            continue
        seen.add(sig)
        with zipfile.ZipFile(zp, "r") as zf:
            for name in zf.namelist():
                if name.lower().endswith(".glb"):
                    raw = zf.read(name)
                    info = parse_glb_json(raw)
                    info["zip"] = zp.name
                    info["entry"] = name
                    glb_reports.append(info)

out = Path.home() / "WAFA_Project/Reports/glb_inspection.json"
out.write_text(json.dumps(glb_reports, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"[OK] Inspected {len(glb_reports)} GLB file(s). Report: {out}")
