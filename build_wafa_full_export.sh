#!/data/data/com.termux/files/usr/bin/bash
set -e

WORK_DIR="$HOME/WAFA_Project"
GAME_DIR="$WORK_DIR/WAFA_Game_Complete"
DEST_RELEASE="/sdcard/Download/WAFA_Release"
mkdir -p "$GAME_DIR/Core" "$DEST_RELEASE"

cat << 'PYEOF' > "$GAME_DIR/Core/wafa_launcher.py"
import json
from pathlib import Path
from wafa_game_engine import WAFAGameEngine, MAX_PLAYERS, RIG_BONES


def run_launcher():
    proj = Path.home() / "WAFA_Project"
    engine = WAFAGameEngine(proj)

    glb_count = sum(1 for _ in proj.rglob("*.glb"))
    png_count = sum(1 for _ in proj.rglob("*.png"))
    json_count = sum(1 for _ in proj.rglob("*.json"))
    parts = engine.available_parts()

    match_erangel = engine.spawn_match(player_count=30, map_id="WAFA_MAP_ERANGEL_WIDE", grid_size="4x4")
    match_arena = engine.spawn_match(player_count=16, map_id="WAFA_MAP_ARENA_GRID", grid_size="2x2")

    launcher_state = {
        "game": "WAFA",
        "mode": "PURE_PYTHON_OFFLINE_30P_2000BONES",
        "max_players_cap": MAX_PLAYERS,
        "rig_bones_full_weight": RIG_BONES,
        "parts_detected": len(parts),
        "assets_inventory": {
            "glb_models": glb_count,
            "png_renders": png_count,
            "json_configs": json_count,
        },
        "maps_ready": {
            "erangel_wide": match_erangel,
            "arena_grid_2x2_sample": match_arena,
            "arena_supported_grids": ["1x1", "2x2", "3x3", "4x4", "5x5", "6x6"],
        },
    }

    out_path = GAME_DIR_PATH = Path(__file__).resolve().parent.parent / "Assets_Index/wafa_launcher_state.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(launcher_state, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] WAFA Launcher Ready | Parts: {len(parts)} | GLB: {glb_count} | PNG: {png_count} | JSON: {json_count}")


if __name__ == "__main__":
    run_launcher()
PYEOF

python "$GAME_DIR/Core/wafa_launcher.py"
cd "$WORK_DIR"
zip -r -u "$DEST_RELEASE/WAFA_Game_Complete.zip" WAFA_Game_Complete
zip -r -u "$DEST_RELEASE/WAFA_Full_Project_AllParts.zip" . -x "*.zip"
cp "$DEST_RELEASE/WAFA_Full_Project_AllParts.zip" /sdcard/Download/WAFA_Full_Project_AllParts.zip

ls -lh "$DEST_RELEASE/WAFA_Game_Complete.zip" "$DEST_RELEASE/WAFA_Full_Project_AllParts.zip" /sdcard/Download/WAFA_Full_Project_AllParts.zip
echo "=== FULL WAFA PROJECT EXPORTED & READY ==="
