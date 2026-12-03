import json
import struct
from pathlib import Path

PROJECT_ROOT = Path.home() / "WAFA_Project"
PART10_DIR = PROJECT_ROOT / "WAFA_Assets_Part10"
REPORTS_DIR = PROJECT_ROOT / "Reports"


def check_glb_header(path: Path) -> dict:
    raw = path.read_bytes()
    if len(raw) < 20 or raw[:4] != b"glTF":
        return {"ok": False, "bytes": len(raw), "error": "invalid_glb_header"}
    _, version, total_len = struct.unpack("<4sII", raw[:12])
    return {"ok": True, "version": version, "bytes": total_len}


def main() -> None:
    parts = sorted([p for p in PROJECT_ROOT.glob("WAFA_Assets_Part*") if p.is_dir()])
    merged_assets = []
    glb_checks = []
    missing_manifests = []

    for p in parts:
        manifest_path = p / "asset_manifest.json"
        if not manifest_path.exists():
            missing_manifests.append(p.name)

        for f in sorted(p.rglob("*")):
            if not f.is_file():
                continue
            rel = str(f.relative_to(PROJECT_ROOT))
            sz = f.stat().st_size
            merged_assets.append({"path": rel, "bytes": sz})

            if f.suffix.lower() == ".glb":
                res = check_glb_header(f)
                res["path"] = rel
                glb_checks.append(res)

    world_json = PROJECT_ROOT / "WAFA_Assets_Part04/World/world_layout.json"
    world_summary = {}
    if world_json.exists():
        wdata = json.loads(world_json.read_text(encoding="utf-8"))
        world_summary = {
            "map_name": wdata.get("map_name"),
            "max_players": wdata.get("max_players"),
            "zones_count": len(wdata.get("zones", [])),
            "vehicle_spawns_count": len(wdata.get("vehicle_spawns", [])),
            "loot_spawns_count": len(wdata.get("loot_spawns", [])),
            "safe_zone_phases_count": len(wdata.get("safe_zone_phases", [])),
        }

    total_bytes = sum(item["bytes"] for item in merged_assets)
    invalid_glbs = [g for g in glb_checks if not g.get("ok")]

    report = {
        "game": "WAFA",
        "parts_scanned": [p.name for p in parts],
        "total_files": len(merged_assets),
        "total_bytes": total_bytes,
        "total_mb": round(total_bytes / (1024 * 1024), 3),
        "glb_files_checked": len(glb_checks),
        "invalid_glb_count": len(invalid_glbs),
        "missing_manifests": missing_manifests,
        "world_summary": world_summary,
    }

    (REPORTS_DIR / "full_integration_check.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (PART10_DIR / "merged_project_index.json").write_text(
        json.dumps({"report": report, "assets": merged_assets}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    manifest = {
        "package_name": "WAFA_Assets_Part10",
        "version": "1.0.0-rc1",
        "game": "WAFA",
        "description_ar": "فحص شامل لصحة ملفات GLB وحزم المشروع وتوليد فهرس الدمج الموحد.",
        "dependencies": [f"WAFA_Assets_Part{i:02d}" for i in range(1, 10)],
        "files": [
            "merged_project_index.json",
            "Tools/verify_and_merge_all_parts.py",
            "README_AR.md",
        ],
    }
    (PART10_DIR / "asset_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (PART10_DIR / "README_AR.md").write_text(
        "# WAFA Assets Part 10 — الفحص الشامل وفهرس الدمج\n\nيتحقق هذا الجزء من سلامة ملفات GLB وملفات التوثيق ويولّد `merged_project_index.json` و`Reports/full_integration_check.json`.\n",
        encoding="utf-8",
    )

    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
