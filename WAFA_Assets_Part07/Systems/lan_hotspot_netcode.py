import json
import socket
import time
from dataclasses import dataclass, field, asdict
from typing import Dict, List


MAX_PLAYERS = 50
DEFAULT_UDP_PORT = 37077
BROADCAST_PORT = 37078
ANDROID_TICK_HZ = 20  # 20Hz يوازن بين الاستجابة وأداء الهواتف و50 لاعبًا على Hotspot


@dataclass
class PlayerNetState:
    player_id: str
    nickname: str
    character_sex: str  # "male" | "female"
    outfit_id: str
    pos: List[float] = field(default_factory=lambda: [0.0, 20.0, 0.0])
    yaw: float = 0.0
    hp: int = 100
    armor: int = 0
    alive: bool = True
    last_seen: float = field(default_factory=time.time)


@dataclass
class RoomSession:
    room_code: str
    host_name: str
    mode: str = "solo"  # "solo" | "squad"
    state: str = "LOBBY"  # "LOBBY" | "IN_MATCH" | "FINISHED"
    max_players: int = MAX_PLAYERS
    players: Dict[str, PlayerNetState] = field(default_factory=dict)

    def add_player(self, player: PlayerNetState) -> bool:
        if len(self.players) >= self.max_players:
            return False
        if self.state != "LOBBY":
            return False
        self.players[player.player_id] = player
        return True

    def start_match(self) -> bool:
        if len(self.players) < 1:
            return False
        self.state = "IN_MATCH"
        return True

    def alive_players(self) -> List[PlayerNetState]:
        return [p for p in self.players.values() if p.alive]

    def evaluate_win_loss(self, local_player_id: str) -> str:
        alive = self.alive_players()
        local = self.players.get(local_player_id)
        if local and not local.alive:
            return "DEFEAT"
        if self.state == "IN_MATCH" and len(alive) == 1 and alive[0].player_id == local_player_id:
            self.state = "FINISHED"
            return "VICTORY"
        return "PLAYING"

    def to_snapshot(self) -> dict:
        return {
            "room_code": self.room_code,
            "host_name": self.host_name,
            "mode": self.mode,
            "state": self.state,
            "alive_count": len(self.alive_players()),
            "total_players": len(self.players),
            "players": {k: asdict(v) for k, v in self.players.items()},
        }


class HotspotLanTransport:
    """إرسال واستقبال حزم الشبكة المحلية على Wi-Fi Hotspot بدون إنترنت."""

    def __init__(self, bind_ip: str = "0.0.0.0", udp_port: int = DEFAULT_UDP_PORT):
        self.bind_ip = bind_ip
        self.udp_port = udp_port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.sock.settimeout(0.2)
        self.sock.bind((self.bind_ip, self.udp_port))

    def send_packet(self, target_ip: str, payload: dict) -> None:
        raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        if len(raw) <= 1200:  # الحفاظ على حجم حزمة آمن لتجنب التجزئة على Wi-Fi
            self.sock.sendto(raw, (target_ip, self.udp_port))

    def broadcast_discovery(self, room_code: str, host_ip: str, players_count: int) -> None:
        msg = {
            "type": "WAFA_LAN_DISCOVER",
            "game": "WAFA",
            "room_code": room_code,
            "host_ip": host_ip,
            "port": self.udp_port,
            "players": players_count,
            "max_players": MAX_PLAYERS,
        }
        raw = json.dumps(msg, separators=(",", ":")).encode("utf-8")
        self.sock.sendto(raw, ("255.255.255.255", BROADCAST_PORT))

    def close(self) -> None:
        self.sock.close()


if __name__ == "__main__":
    room = RoomSession(room_code="WAFA50", host_name="Host_Android", mode="solo")
    room.add_player(PlayerNetState("p1", "Wafa_1", "female", "Recon_Olive", [0.0, 20.0, 0.0]))
    room.add_player(PlayerNetState("p2", "Wafa_2", "male", "Urban_Black", [25.0, 20.0, 10.0]))
    room.start_match()
    room.players["p2"].alive = False
    print(json.dumps({"snapshot": room.to_snapshot(), "outcome_p1": room.evaluate_win_loss("p1")}, ensure_ascii=False, indent=2))
