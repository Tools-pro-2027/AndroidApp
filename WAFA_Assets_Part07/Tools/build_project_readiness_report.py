import json
from pathlib import Path

PROJECT_ROOT = Path.home() / "WAFA_Project"
REPORTS_DIR = PROJECT_ROOT / "Reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    parts = sorted(PROJECT_ROOT.glob("WAFA_Assets_Part*"))
    zips = sorted(PROJECT_ROOT.glob("WAFA_Assets_Part*.zip"))

    part_summaries = []
    total_real_bytes = 0

    for p in parts:
        if not p.is_dir():
            continue
        files = [f for f in p.rglob("*") if f.is_file()]
        p_bytes = sum(f.stat().st_size for f in files)
        total_real_bytes += p_bytes
        part_summaries.append({
            "folder": p.name,
            "file_count": len(files),
            "bytes": p_bytes,
            "mb": round(p_bytes / (1024 * 1024), 3),
        })

    manifest = {
        "package_name": "WAFA_Assets_Part07",
        "version": "0.7.0-alpha",
        "game": "WAFA",
        "description_ar": "أنظمة الشبكة المحلية عبر Wi-Fi Hotspot لـ 50 لاعبًا، منطق الفوز والخسارة، هيكل AndroidManifest الأفقي، وتقرير جاهزية الحزم.",
        "dependencies": [
            "WAFA_Assets_Part01",
            "WAFA_Assets_Part02",
            "WAFA_Assets_Part03",
            "WAFA_Assets_Part04",
            "WAFA_Assets_Part05",
            "WAFA_Assets_Part06",
        ],
        "files": [
            "Systems/lan_hotspot_netcode.py",
            "Systems/match_state_machine.py",
            "Android_App_Scaffold/app/src/main/AndroidManifest.xml",
            "Tools/build_project_readiness_report.py",
            "README_AR.md",
        ],
    }
    (PROJECT_ROOT / "WAFA_Assets_Part07/asset_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    readme = """# WAFA Assets Part 07 — الشبكة المحلية وأنظمة المباراة وهيكل Android

يحتوي هذا الجزء على:
- **الشبكة المحلية (`Systems/lan_hotspot_netcode.py`):** إدارة غرف حتى 50 لاعبًا عبر Wi-Fi Hotspot بدون إنترنت، واكتشاف المضيف محليًا.
- **حالة المباراة (`Systems/match_state_machine.py`):** التحقق من الدائرة الآمنة وحساب الضرر وحالات الفوز والخسارة.
- **هيكل Android (`Android_App_Scaffold/app/src/main/AndroidManifest.xml`):** ضبط الاتجاه الأفقي `sensorLandscape` ومتطلبات OpenGL ES 3.0 والشبكة المحلية.
"""
    (PROJECT_ROOT / "WAFA_Assets_Part07/README_AR.md").write_text(readme, encoding="utf-8")

    readiness = {
        "game": "WAFA",
        "parts_directories": part_summaries,
        "zip_archives": [
            {"name": z.name, "bytes": z.stat().st_size, "mb": round(z.stat().st_size / (1024 * 1024), 3)}
            for z in zips
        ],
        "current_real_assets_mb": round(total_real_bytes / (1024 * 1024), 3),
        "target_final_size_gb": 5.0,
        "gap_to_5gb_mb": round(max(0.0, 5.0 * 1024.0 - (total_real_bytes / (1024 * 1024))), 3),
        "note_ar": "الأحجام الحالية تمثل النماذج الأولية والسكربتات والملفات الفعلية؛ الوصول إلى ~5GB يتطلب إضافة خامات PBR عالية الدقة ومجسمات بيئة وشخصيات وأصوات تفصيلية دون ملفات وهمية.",
    }
    out_report = REPORTS_DIR / "project_readiness.json"
    out_report.write_text(json.dumps(readiness, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Readiness report saved: {out_report} | Current real assets: {readiness['current_real_assets_mb']} MB")


if __name__ == "__main__":
    main()
