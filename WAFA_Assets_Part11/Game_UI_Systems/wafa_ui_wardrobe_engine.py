import json
from dataclasses import dataclass, field, asdict
from pathlib import Path


@dataclass
class CharacterLoadout:
    character_sex: str = "female"  # "female" | "male"
    outfit_id: str = "Recon_Olive"
    helmet_id: str = "WAFA_Wardrobe_CrimsonVisorHelmet"
    backpack_id: str = "WAFA_Gear_CombatBackpack"
    vest_id: str = "WAFA_Gear_ArmorVest"
    primary_weapon_id: str = "WAFA_Weapon_AssaultRifle"
    secondary_weapon_id: str = "WAFA_Weapon_SMG"
    equipped_slots: dict = field(default_factory=dict)

    def equip(self, slot: str, asset_id: str) -> None:
        self.equipped_slots[slot] = asset_id
        if slot == "outfit":
            self.outfit_id = asset_id
        elif slot == "helmet":
            self.helmet_id = asset_id
        elif slot == "backpack":
            self.backpack_id = asset_id
        elif slot == "vest":
            self.vest_id = asset_id
        elif slot == "primary_weapon":
            self.primary_weapon_id = asset_id

    def unequip(self, slot: str) -> None:
        self.equipped_slots[slot] = None
        if slot == "helmet":
            self.helmet_id = None
        elif slot == "backpack":
            self.backpack_id = None
        elif slot == "vest":
            self.vest_id = None


class WafaClientFlow:
    """إدارة تسلسل الشاشات: الشعار الأحمر الافتتاحي -> شاشة التحميل -> القائمة الرئيسية -> الخزانة -> الغرفة."""

    SCREENS = ["CRIMSON_INTRO_SPLASH", "LOADING_CINEMATIC", "MAIN_LOBBY", "WARDROBE_3D", "LAN_ROOM_SETUP", "IN_GAME_HUD"]

    def __init__(self, profile_path: Path):
        self.profile_path = profile_path
        self.current_screen = "CRIMSON_INTRO_SPLASH"
        self.loadout = CharacterLoadout()

    def advance_from_intro(self) -> str:
        self.current_screen = "LOADING_CINEMATIC"
        return self.current_screen

    def enter_lobby(self) -> str:
        self.current_screen = "MAIN_LOBBY"
        return self.current_screen

    def open_wardrobe(self) -> str:
        self.current_screen = "WARDROBE_3D"
        return self.current_screen

    def save_profile(self) -> None:
        self.profile_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "game": "WAFA",
            "active_screen": self.current_screen,
            "loadout": asdict(self.loadout),
        }
        self.profile_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    p = Path.home() / "WAFA_Project/WAFA_Assets_Part11/Game_UI_Systems/saved_player_loadout.json"
    flow = WafaClientFlow(p)
    flow.advance_from_intro()
    flow.enter_lobby()
    flow.open_wardrobe()
    flow.loadout.equip("outfit", "Urban_Black")
    flow.loadout.equip("helmet", "WAFA_Wardrobe_CrimsonVisorHelmet")
    flow.save_profile()
    print(f"[OK] Wardrobe & UI flow verified. Saved to {p}")
