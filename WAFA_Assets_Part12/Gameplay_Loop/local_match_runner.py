import json
import sys
from pathlib import Path

PROJECT_ROOT = Path.home() / "WAFA_Project"
sys.path.insert(0, str(PROJECT_ROOT / "WAFA_Assets_Part07/Systems"))
sys.path.insert(0, str(PROJECT_ROOT / "WAFA_Assets_Part11/Game_UI_Systems"))

from lan_hotspot_netcode import PlayerNetState, RoomSession
from match_state_machine import apply_zone_damage, is_outside_safe_zone, load_world_phases
from wafa_ui_wardrobe_engine import WafaClientFlow


def run_integrated_cycle() -> dict:
    profile_file = PROJECT_ROOT / "WAFA_Assets_Part11/Game_UI_Systems/saved_player_loadout.json"
    flow = WafaClientFlow(profile_file)
    if profile_file.exists():
        saved = json.loads(profile_file.read_text(encoding="utf-8"))
        ld = saved.get("loadout", {})
        flow.loadout.character_sex = ld.get("character_sex", flow.loadout.character_sex)
        flow.loadout.outfit_id = ld.get("outfit_id", flow.loadout.outfit_id)
        flow.loadout.helmet_id = ld.get("helmet_id", flow.loadout.helmet_id)

    flow.advance_from_intro()
    flow.enter_lobby()

    world_file = PROJECT_ROOT / "WAFA_Assets_Part04/World/world_layout.json"
    phases = load_world_phases(world_file)
    p1 = phases[0]

    room = RoomSession(room_code="WAFA_LAN_01", host_name="Local_Host", mode="solo")
    local_p = PlayerNetState(
        player_id="local_1",
        nickname="WAFA_Hero",
        character_sex=flow.loadout.character_sex,
        outfit_id=flow.loadout.outfit_id,
        pos=[1200.0, 10.0, 0.0],  # خارج الدائرة الآمنة لاختبار تأثير الدائرة
        hp=100,
        alive=True,
    )
    enemy_p = PlayerNetState(
        player_id="bot_2",
        nickname="Rival_02",
        character_sex="male",
        outfit_id="Recon_Olive",
        pos=[40.0, 18.0, 20.0],
        hp=100,
        alive=True,
    )
    room.add_player(local_p)
    room.add_player(enemy_p)
    room.start_match()

    outside = is_outside_safe_zone(local_p.pos[0], local_p.pos[2], 0.0, 0.0, p1["radius"])
    if outside:
        local_p.hp = apply_zone_damage(local_p.hp, int(p1["damage_per_sec"]), 3.0)

    # تحريك اللاعب للداخل والقضاء على المنافس لاختبار الفوز
    local_p.pos = [35.0, 18.0, 20.0]
    enemy_p.hp = 0
    enemy_p.alive = False
    outcome = room.evaluate_win_loss("local_1")

    return {
        "screen_reached": flow.current_screen,
        "equipped_outfit": flow.loadout.outfit_id,
        "equipped_helmet": flow.loadout.helmet_id,
        "outside_p1_checked": outside,
        "hp_after_zone_tick": local_p.hp,
        "match_outcome": outcome,
        "room_state": room.state,
    }


if __name__ == "__main__":
    summary = run_integrated_cycle()
    out = PROJECT_ROOT / "Reports/local_match_cycle_report.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"[OK] Saved cycle report to {out}")
