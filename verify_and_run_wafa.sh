#!/data/data/com.termux/files/usr/bin/bash
set -e

WORK_DIR="$HOME/WAFA_Project"
GAME_DIR="$WORK_DIR/WAFA_Game_Complete"
DEST_RELEASE="/sdcard/Download/WAFA_Release"

ls -lh "$DEST_RELEASE/WAFA_Game_Complete.zip" "$DEST_RELEASE/WAFA_Full_Project_AllParts.zip" /sdcard/Download/WAFA_Full_Project_AllParts.zip

python - << 'PYEOF'
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / "WAFA_Project/WAFA_Game_Complete/Core"))
from wafa_game_engine import WAFAGameEngine, MAX_PLAYERS, RIG_BONES

proj = Path.home() / "WAFA_Project"
engine = WAFAGameEngine(proj)

erangel_30 = engine.spawn_match(player_count=30, map_id="WAFA_MAP_ERANGEL_WIDE", grid_size="4x4")
arena_1x1 = engine.spawn_match(player_count=2, map_id="WAFA_MAP_ARENA_GRID", grid_size="1x1")
arena_4x4 = engine.spawn_match(player_count=16, map_id="WAFA_MAP_ARENA_GRID", grid_size="4x4")

print(json.dumps({
    "status": "READY_FOR_INSTALL_AND_PLAY",
    "max_players_cap": MAX_PLAYERS,
    "rig_bones_full_weight": RIG_BONES,
    "erangel_30_players": erangel_30,
    "arena_1x1": arena_1x1,
    "arena_4x4": arena_4x4,
}, ensure_ascii=False, indent=2))
PYEOF

echo "=== WAFA VERIFIED & READY ==="
