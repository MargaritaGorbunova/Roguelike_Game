"""Save Repository - serialization and persistence of the full game state"""

import json
import os
from typing import Optional

from domain.entities.game_session import GameSession
from domain.entities.player import Player, ActiveEffect
from domain.entities.level import Level
from domain.entities.room import Room
from domain.entities.corridor import Corridor
from domain.entities.item import Item, ItemType
from domain.entities.backpack import Backpack
from domain.entities.run_stats import RunStats
from domain.entities.enemy import EnemyType
from domain.entities.enemies.zombie import Zombie
from domain.entities.enemies.vampire import Vampire
from domain.entities.enemies.ghost import Ghost
from domain.entities.enemies.ogre import Ogre
from domain.entities.enemies.snake_mage import SnakeMage
from domain.entities.enemies.mimic import Mimic


# Файл сохранения — рядом с этим модулем (в той же папке, что stats.json)
SAVE_FILE = os.path.join(os.path.dirname(__file__), "savegame.json")

_ENEMY_CLASSES = {
    EnemyType.ZOMBIE:     Zombie,
    EnemyType.VAMPIRE:    Vampire,
    EnemyType.GHOST:      Ghost,
    EnemyType.OGRE:       Ogre,
    EnemyType.SNAKE_MAGE: SnakeMage,
    EnemyType.MIMIC:      Mimic,
}


# ====================================================================== #
#  Item                                                                    #
# ====================================================================== #

def _item_to_dict(item: Item) -> dict:
    return {
        "item_type":        item.item_type.value,
        "name":             item.name,
        "symbol":           item.symbol,
        "health_restore":   item.health_restore,
        "max_health_bonus": item.max_health_bonus,
        "dexterity_bonus":  item.dexterity_bonus,
        "strength_bonus":   item.strength_bonus,
        "is_temporary":     item.is_temporary,
        "duration_turns":   item.duration_turns,
        "weapon_strength":  item.weapon_strength,
        "value":            item.value,
        "key_color":        item.key_color,
    }


def _item_from_dict(data: dict) -> Item:
    return Item(
        item_type        = ItemType(data["item_type"]),
        name             = data["name"],
        symbol           = data["symbol"],
        health_restore   = data.get("health_restore",   0),
        max_health_bonus = data.get("max_health_bonus", 0),
        dexterity_bonus  = data.get("dexterity_bonus",  0),
        strength_bonus   = data.get("strength_bonus",   0),
        is_temporary     = data.get("is_temporary",     False),
        duration_turns   = data.get("duration_turns",   0),
        weapon_strength  = data.get("weapon_strength",  0),
        value            = data.get("value",            0),
        key_color        = data.get("key_color",        ""),
    )


# ====================================================================== #
#  Backpack                                                                #
# ====================================================================== #

def _backpack_to_dict(bp: Backpack) -> dict:
    slots = {
        item_type.value: [_item_to_dict(i) for i in items]
        for item_type, items in bp.slots.items()
    }
    return {
        "slots":           slots,
        "equipped_weapon": _item_to_dict(bp.equipped_weapon) if bp.equipped_weapon else None,
    }


def _backpack_from_dict(data: dict) -> Backpack:
    bp = Backpack()
    for type_str, items_data in data["slots"].items():
        bp.slots[ItemType(type_str)] = [_item_from_dict(i) for i in items_data]
    ew = data.get("equipped_weapon")
    bp.equipped_weapon = _item_from_dict(ew) if ew else None
    return bp


# ====================================================================== #
#  Player                                                                  #
# ====================================================================== #

def _player_to_dict(player: Player) -> dict:
    return {
        "position":       list(player.get_position()),
        "angle": player.get_angle(),
        "health":         player.get_health(),
        "max_health":     player.get_max_health(),
        "strength":       player.get_strength(),
        "dexterity":      player.get_dexterity(),
        "active_effects": [
            {"stat": e.stat, "bonus": e.bonus,
             "turns_left": e.turns_left, "name": e.name}
            for e in player.active_effects
        ],
        "backpack":       _backpack_to_dict(player.backpack),
        "keys":           list(player.keys),
    }


def _player_from_dict(data: dict) -> Player:
    player = Player(
        position   = tuple(data["position"]),
        health     = data["health"],
        max_health = data["max_health"],
        strength   = data["strength"],
        dexterity  = data["dexterity"],
    )
    player.set_angle(data.get("angle", 0.0))
    player.active_effects = [
        ActiveEffect(
            stat       = e["stat"],
            bonus      = e["bonus"],
            turns_left = e["turns_left"],
            name       = e["name"],
        )
        for e in data.get("active_effects", [])
    ]
    player.backpack = _backpack_from_dict(data["backpack"])
    player.keys = set(data.get("keys", []))
    return player


# ====================================================================== #
#  Level                                                                   #
# ====================================================================== #

def _level_to_dict(level: Level) -> dict:
    # Индекс комнат нужен для сохранения ссылок (start_room, exit_room, enemy.room)
    room_index = {id(r): i for i, r in enumerate(level.rooms)}

    rooms = [
        {"x": r.x, "y": r.y, "width": r.width, "height": r.height}
        for r in level.rooms
    ]
    corridors = [
        {"start": list(c.start), "end": list(c.end), "path": [list(p) for p in c.path]}
        for c in level.corridors
    ]
    enemies = [
        {
            "enemy_type":      e.enemy_type.value,
            "position":        list(e.get_position()),
            "health":          e.get_health(),
            "max_health":      e.get_max_health(),
            "strength":        e.get_strength(),
            "dexterity":       e.get_dexterity(),
            "hostility":       e.hostility,
            "is_chasing":      e.is_chasing,
            "is_returning":    e.is_returning,
            "is_visible":      e.is_visible,
            "move_chance":     e.move_chance,
            "treasure_reward": e.treasure_reward,
            "room_index":      room_index.get(id(e.room)),
        }
        for e in level.enemies
    ]
    items = {
        f"{x},{y}": _item_to_dict(item)
        for (x, y), item in level.items.items()
    }
    explored_room_indices = [
        room_index[id(r)] for r in level.explored_rooms
        if id(r) in room_index
    ]

    return {
        "level_number":          level.level_number,
        "width":                 level.width,
        "height":                level.height,
        "rooms":                 rooms,
        "corridors":             corridors,
        "start_room_index":      room_index.get(id(level.start_room)),
        "exit_room_index":       room_index.get(id(level.exit_room)),
        "exit_pos":              list(level.exit_pos) if level.exit_pos else None,
        "items":                 items,
        "enemies":               enemies,
        "fog_enabled":           level.fog_enabled,
        "explored_room_indices": explored_room_indices,
        "explored_corridors":    [list(p) for p in level.explored_corridors],
        "locked_doors":          {f"{x},{y}": color for (x, y), color in level.locked_doors.items()},
    }


def _level_from_dict(data: dict) -> Level:
    level = Level(
        level_number = data["level_number"],
        width        = data["width"],
        height       = data["height"],
    )

    # Rooms — восстанавливаем список целиком, чтобы потом ссылаться по индексу
    rooms = [
        Room(x=r["x"], y=r["y"], width=r["width"], height=r["height"])
        for r in data["rooms"]
    ]
    for r in rooms:
        level.add_room(r)

    # Corridors
    for c in data["corridors"]:
        level.add_corridor(Corridor(
            start = tuple(c["start"]),
            end   = tuple(c["end"]),
            path  = [tuple(p) for p in c["path"]],
        ))

    # start_room / exit_room / exit_pos
    sri = data.get("start_room_index")
    eri = data.get("exit_room_index")
    if sri is not None:
        level.start_room = rooms[sri]
    if eri is not None:
        level.exit_room = rooms[eri]
    ep = data.get("exit_pos")
    level.exit_pos = tuple(ep) if ep else None

    # Items on the floor
    for key, item_data in data.get("items", {}).items():
        x, y = map(int, key.split(","))
        level.items[(x, y)] = _item_from_dict(item_data)

    # Enemies
    for ed in data.get("enemies", []):
        cls   = _ENEMY_CLASSES[EnemyType(ed["enemy_type"])]
        enemy = cls(position=tuple(ed["position"]), scale=1.0)

        # Перезаписываем всё сохранёнными значениями (scale=1.0 выше — заглушка)
        enemy.health          = ed["health"]
        enemy.max_health      = ed["max_health"]
        enemy.strength        = ed["strength"]
        enemy.dexterity       = ed["dexterity"]
        enemy.hostility       = ed["hostility"]
        enemy.is_chasing      = ed["is_chasing"]
        enemy.is_returning    = ed["is_returning"]
        enemy.is_visible      = ed["is_visible"]
        enemy.move_chance     = ed["move_chance"]
        enemy.treasure_reward = ed["treasure_reward"]
        ri = ed.get("room_index")
        enemy.room = rooms[ri] if ri is not None and ri < len(rooms) else None

        level.add_enemy(enemy)

    # Fog of War
    level.fog_enabled = data.get("fog_enabled", True)
    for ri in data.get("explored_room_indices", []):
        if ri < len(rooms):
            level.explored_rooms.add(rooms[ri])
    for pt in data.get("explored_corridors", []):
        level.explored_corridors.add(tuple(pt))
    for key, color in data.get("locked_doors", {}).items():
        x, y = map(int, key.split(","))
        level.add_locked_door(x, y, color)

    return level


# ====================================================================== #
#  Public API                                                              #
# ====================================================================== #

class SaveRepository:
    """
    Handles saving and loading the full game state to/from a JSON file.

    Data layer component — knows nothing about the game loop.
    One save slot: saving always overwrites the previous file.
    """

    def __init__(self, path: str = SAVE_FILE) -> None:
        self.path = path

    def save(self, session: GameSession) -> None:
        """Serialize the full game session and write it to disk."""
        data = {
            "level_number": session.level_number,
            "is_running":   session.is_running,
            "difficulty_bias": session.get_difficulty_bias(),
            "level_attacks_start": session._level_attacks_start,
            "level_hits_start": session._level_hits_start,
            "level_food_start": session._level_food_start,
            "level_elixirs_start": session._level_elixirs_start,
            "player":       _player_to_dict(session.player),
            "level":        _level_to_dict(session.current_level),
            "stats":        session.stats.to_dict(),
        }
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load(self) -> Optional[GameSession]:
        """
        Load a saved game session from disk.

        Returns:
            A fully reconstructed GameSession, or None if the file
            does not exist or is corrupted.
        """
        if not os.path.exists(self.path):
            return None
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError):
            return None

        player = _player_from_dict(data["player"])
        level  = _level_from_dict(data["level"])
        stats  = RunStats.from_dict(data["stats"])

        session              = GameSession(player=player, level=level, nickname=stats.nickname)
        session.level_number = data["level_number"]
        session.is_running   = data["is_running"]
        session.stats        = stats
        session.set_progress_metrics(
            difficulty_bias=data.get("difficulty_bias", 0),
            level_attacks_start=data.get("level_attacks_start", stats.attacks_made),
            level_hits_start=data.get("level_hits_start", stats.hits_taken),
            level_food_start=data.get("level_food_start", stats.food_eaten),
            level_elixirs_start=data.get("level_elixirs_start", stats.elixirs_used),
        )
        return session

    def has_save(self) -> bool:
        """Return True if a save file exists on disk."""
        return os.path.exists(self.path)

    def delete_save(self) -> None:
        """Remove the save file (call after loading to prevent reload loops)."""
        if os.path.exists(self.path):
            os.remove(self.path)
