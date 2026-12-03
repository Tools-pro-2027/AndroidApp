import json
import zipfile
from pathlib import Path

search_roots = [Path.home() / "storage/downloads", Path.home(), Path.cwd()]
found_zips = {}

for root in search_roots:
    if not root.exists():
        continue
    for zp in root.glob("WAFA_Assets_Part*.zip"):
        try:
            key = (zp.name, zp.stat().st_size)
            if key not in found_zips:
                found_zips[key] = zp
        except OSError:
            pass

report = {"found_zips": []}
for (_, size), zp in sorted(found_zips.items()):
    entry = {"file": str(zp), "size_bytes": size, "entries": []}
    try:
        with zipfile.ZipFile(zp, "r") as zf:
            for info in zf.infolist():
                entry["entries"].append({"name": info.filename, "size": info.file_size})
    except Exception as e:
        entry["error"] = str(e)
    report["found_zips"].append(entry)

out_path = Path.home() / "WAFA_Project/Reports/zip_audit.json"
out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"[OK] Audit saved to {out_path} ({len(report['found_zips'])} zip(s) scanned)")
