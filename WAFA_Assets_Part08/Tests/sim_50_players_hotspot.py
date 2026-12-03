import json
import math
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path.home() / "WAFA_Project/WAFA_Assets_Part07/Systems"))
from lan_hotspot_netcode import MAX_PLAYERS, PlayerNetState, RoomSession, HotspotLanTransport
from match_state_machine import apply_zone_damage, is_outside_safe_zone, load_world_phases


def run_simulation(seed: int = 2026) -> dict:
    rng = random.Random(seed)
    room = RoomSession(room_code="WAFA50_LAN", host_name="WAFA_Hotspot_Host", mode="squad")

    outfits = ["Desert_Sand", "Recon_Olive", "Urban_Black"]
    sexes = ["female", "male"]

    for i in range(1, MAX_PLAYERS + 1):
        pid = f"p_{i:02d}"
        angle = (2.0 * math.pi * i) / MAX_PLAYERS
        radius = rng.uniform(80.0, 950.0)
        px = round(math.cos(angle) * radius, 2)
        pz = round(math.sin(angle) * radius, 2)
        p = PlayerNetState(
            player_id=pid,
            nickname=f"WafaPlayer_{i:02d}",
            character_sex=sexes[i % 2],
            outfit_id=outfits[i % len(outfits)],
            pos=[px, 20.0, pz],
            yaw=round(rng.uniform(-180.0, 180.0), 1),
            hp=100,
            armor=rng.choice([0, 25, 50]),
            alive=True,
        )
        assert room.add_player(p), f"Failed adding player {pid}"

    assert room.start_match(), "Match failed to start"

    world_json = Path.home() / "WAFA_Project/WAFA_Assets_Part04/World/world_layout.json"
    phases = load_world_phases(world_json)
    p1_phase = phases[0] if phases else {"radius": 1050.0, "damage_per_sec": 2}

    transport = HotspotLanTransport(bind_ip="127.0.0.1", udp_port=37099)
    packet_count = 0
    max_packet_bytes = 0

    try:
        # محاكاة 12 جولة تحديث (Tick) مع اشتباكات وتقلص تدريجي للدائرة
        for tick in range(1, 13):
            active_radius = max(120.0, float(p1_phase["radius"]) - (tick * 75.0))
            alive_list = room.alive_players()

            for pl in alive_list:
                # تحريك اللاعب نحو المركز مع انحراف بسيط
                pl.pos[0] = round(pl.pos[0] * 0.90 + rng.uniform(-15.0, 15.0), 2)
                pl.pos[2] = round(pl.pos[2] * 0.90 + rng.uniform(-15.0, 15.0), 2)
                pl.yaw = round((pl.yaw + rng.uniform(-35.0, 35.0)) % 360.0, 1)

                if is_outside_safe_zone(pl.pos[0], pl.pos[2], 0.0, 0.0, active_radius):
                    pl.hp = apply_zone_damage(pl.hp, int(p1_phase.get("damage_per_sec", 2)), 1.0)
                    if pl.hp <= 0:
                        pl.alive = False

            # اشتباكات عشوائية بين الأحياء لتقليص العدد تدريجيًا
            alive_after_zone = room.alive_players()
            if len(alive_after_zone) > 1 and tick < 12:
                eliminations = min(len(alive_after_zone) - 1, rng.randint(2, 5))
                victims = rng.sample(alive_after_zone[1:], k=eliminations)
                for v in victims:
                    v.hp = 0
                    v.alive = False

            snap = room.to_snapshot()
            raw_snap = json.dumps({"type": "STATE_TICK", "tick": tick, "data": snap}, separators=(",", ":")).encode("utf-8")
            transport.send_packet("127.0.0.1", {"type": "PING_TEST", "tick": tick, "alive": snap["alive_count"]})
            packet_count += 1
            max_packet_bytes = max(max_packet_bytes, len(raw_snap))
    finally:
        transport.close()

    # ضمان بقاء لاعب واحد على الأقل إذا تبقى أكثر من واحد في نهاية المحاكاة القصيرة
    rem = room.alive_players()
    if len(rem) > 1:
        for extra in rem[1:]:
            extra.hp = 0
            extra.alive = False

    outcome_p01 = room.evaluate_win_loss("p_01")
    return {
        "simulated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "max_players_configured": MAX_PLAYERS,
        "players_joined": len(room.players),
        "ticks_simulated": packet_count,
        "max_snapshot_bytes": max_packet_bytes,
        "mtu_safe_1200b": max_packet_bytes <= 1200,
        "final_alive_count": len(room.alive_players()),
        "winner_id": room.alive_players()[0].player_id if room.alive_players() else None,
        "p_01_outcome": outcome_p01,
    }


if __name__ == "__main__":
    res = run_simulation()
    out = Path.home() / "WAFA_Project/Reports/sim_50_players_report.json"
    out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=2))
    print(f"[OK] Saved simulation report to {out}")
