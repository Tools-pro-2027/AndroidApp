import json
import math
from pathlib import Path

MAX_PLAYERS = 30
RIG_BONES = 2000


class WAFAGameEngine:
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.max_players = MAX_PLAYERS
        self.rig_bones = RIG_BONES
        self.full_weight_enabled = True
        self.selected_map = "WAFA_MAP_ERANGEL_WIDE"
        self.arena_grid = "4x4"
        self.players = []

    def available_parts(self):
        return sorted(
            p.name for p in self.project_root.iterdir()
            if p.is_dir() and p.name.startswith("WAFA_Assets_Part")
        )

    def spawn_match(self, player_count: int = 30, map_id: str = "WAFA_MAP_ERANGEL_WIDE", grid_size: str = "4x4"):
        count = max(1, min(int(player_count), self.max_players))
        self.selected_map = map_id
        self.arena_grid = grid_size
        self.players = []
        for idx in range(count):
            angle = (2.0 * math.pi * idx) / max(1, count)
            self.players.append({
                "slot": idx + 1,
                "name": f"WAFA_Crimson_{idx + 1:02d}",
                "bones_active": self.rig_bones,
                "full_weight": self.full_weight_enabled,
                "pos": [round(math.cos(angle) * 25.0, 2), 0.0, round(math.sin(angle) * 25.0, 2)],
                "hp": 100,
                "armor": 100,
            })
        return {
            "game": "WAFA",
            "map": self.selected_map,
            "arena_grid": self.arena_grid,
            "spawned_players": len(self.players),
            "max_players_cap": self.max_players,
            "rig_bones_per_player": self.rig_bones,
            "full_weight_enforced": self.full_weight_enabled,
        }


def main():
    proj = Path.home() / "WAFA_Project"
    engine = WAFAGameEngine(proj)
    parts = engine.available_parts()
    glb_files = sorted(str(p.relative_to(proj)) for p in proj.rglob("*.glb"))
    png_files = sorted(str(p.relative_to(proj)) for p in proj.rglob("*.png"))
    json_files = sorted(str(p.relative_to(proj)) for p in proj.rglob("*.json"))

    summary = {
        "game_title": "WAFA",
        "engine_mode": "PURE_PYTHON_NO_GAME_ENGINE",
        "max_players": MAX_PLAYERS,
        "rig_bones": RIG_BONES,
        "full_weight_enforced": True,
        "maps": ["WAFA_MAP_ERANGEL_WIDE", "WAFA_MAP_ARENA_GRID"],
        "arena_grid_options": ["1x1", "2x2", "3x3", "4x4", "5x5", "6x6"],
        "parts_count": len(parts),
        "parts": parts,
        "glb_count": len(glb_files),
        "png_count": len(png_files),
        "json_count": len(json_files),
        "sample_match_erangel_30p": engine.spawn_match(30, "WAFA_MAP_ERANGEL_WIDE", "4x4"),
        "sample_match_arena_4x4": engine.spawn_match(30, "WAFA_MAP_ARENA_GRID", "4x4"),
    }

    out_dir = proj / "WAFA_Game_Complete/Assets_Index"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "wafa_master_build_report.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"[OK] WAFA Master Report: {len(parts)} parts | {len(glb_files)} GLB | {len(png_files)} PNG | {len(json_files)} JSON")


if __name__ == "__main__":
    main()
