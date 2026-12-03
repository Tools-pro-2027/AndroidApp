import json
import socket
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path.home() / "WAFA_Project/WAFA_Assets_Part07/Systems"))
from lan_hotspot_netcode import BROADCAST_PORT, DEFAULT_UDP_PORT, HotspotLanTransport, PlayerNetState, RoomSession


def get_local_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.168.43.1", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def run_host(duration_sec: int = 15) -> None:
    host_ip = get_local_ip()
    room = RoomSession(room_code="WAFA_HOTSPOT", host_name="Host_Phone", mode="squad")
    room.add_player(PlayerNetState("host_01", "WAFA_Host", "male", "Urban_Black", [0.0, 20.0, 0.0]))
    transport = HotspotLanTransport(bind_ip="0.0.0.0", udp_port=DEFAULT_UDP_PORT)
    print(f"[HOST] WAFA Room '{room.room_code}' listening on {host_ip}:{DEFAULT_UDP_PORT} (No Internet Required)")
    end_t = time.time() + duration_sec
    try:
        while time.time() < end_t:
            transport.broadcast_discovery(room.room_code, host_ip, len(room.players))
            try:
                data, addr = transport.sock.recvfrom(2048)
                msg = json.loads(data.decode("utf-8"))
                if msg.get("type") == "JOIN_REQUEST":
                    pid = msg.get("player_id", f"cli_{addr[0]}")
                    room.add_player(
                        PlayerNetState(
                            pid,
                            msg.get("nickname", "Friend_Player"),
                            msg.get("sex", "female"),
                            msg.get("outfit", "Recon_Olive"),
                        )
                    )
                    transport.send_packet(addr[0], {"type": "JOIN_ACCEPTED", "snapshot": room.to_snapshot()})
                    print(f"[HOST] Player joined from {addr[0]} | Total players: {len(room.players)}")
            except socket.timeout:
                pass
            time.sleep(0.5)
    finally:
        transport.close()
    print(f"[HOST] Session test finished. Total connected players: {len(room.players)}")


def run_client(host_ip: str) -> None:
    transport = HotspotLanTransport(bind_ip="0.0.0.0", udp_port=DEFAULT_UDP_PORT)
    print(f"[CLIENT] Sending JOIN_REQUEST to Host {host_ip}:{DEFAULT_UDP_PORT}...")
    try:
        transport.send_packet(
            host_ip,
            {
                "type": "JOIN_REQUEST",
                "player_id": "client_02",
                "nickname": "WAFA_Friend",
                "sex": "female",
                "outfit": "Desert_Sand",
            },
        )
        deadline = time.time() + 5.0
        while time.time() < deadline:
            try:
                data, addr = transport.sock.recvfrom(2048)
                msg = json.loads(data.decode("utf-8"))
                if msg.get("type") == "JOIN_ACCEPTED":
                    print(f"[CLIENT] Connected! Snapshot: {json.dumps(msg['snapshot'], ensure_ascii=False)}")
                    return
            except socket.timeout:
                pass
        print("[CLIENT] No response within timeout. Verify both phones are on the same Wi-Fi Hotspot.")
    finally:
        transport.close()


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "self_test"
    if mode == "host":
        run_host(int(sys.argv[2]) if len(sys.argv) > 2 else 30)
    elif mode == "client":
        if len(sys.argv) < 3:
            print("Usage: python hotspot_two_device_test.py client <HOST_IP>")
            sys.exit(1)
        run_client(sys.argv[2])
    else:
        print(f"[SELF_TEST] Hotspot tool ready. Detected local IP: {get_local_ip()} | UDP Port: {DEFAULT_UDP_PORT} | Discovery Port: {BROADCAST_PORT}")
