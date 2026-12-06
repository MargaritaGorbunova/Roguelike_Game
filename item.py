"""Item entity - collectible objects in the dungeon"""

from enum import Enum
from typing import Optional


class ItemType(Enum):
    """All possible item categories in the game"""
    TREASURE = "treasure"
    FOOD     = "food"
    ELIXIR   = "elixir"
    SCROLL   = "scroll"
    WEAPON   = "weapon"
    KEY      = "key"


class Item:
    """
    Represents a single item in the dungeon.

    One class covers all item types — unused attributes simply stay at 0.
    This keeps JSON serialization (Task 5) straightforward.

    Attributes:
        item_type:        Category of the item (ItemType enum).
        name:             Human-readable name shown in the UI.
        symbol:           Single character used by the renderer.

        health_restore:   HP restored when food is eaten.

        max_health_bonus: Max HP added by a scroll or elixir.
        dexterity_bonus:  Dexterity added by a scroll or elixir.
        strength_bonus:   Strength added by a scroll, elixir, or weapon.
        is_temporary:     True  → elixir (effect wears off after duration_turns).
                          False → scroll (permanent).
        duration_turns:   How many turns an elixir effect lasts (0 = permanent).

        weapon_strength:  Bonus strength provided by a weapon when equipped.

        value:            Treasure points added to the player's score.
    """

    # Default display symbols per item type (classic roguelike convention)
    DEFAULT_SYMBOLS: dict = {
        ItemType.TREASURE: "*",
        ItemType.FOOD:     "%",
        ItemType.ELIXIR:   "!",
        ItemType.SCROLL:   "?",
        ItemType.WEAPON:   "/",
        ItemType.KEY:      "k",
    }

    def __init__(
        self,
        item_type: ItemType,
        name: str,
        symbol: Optional[str] = None,
        # Food
        health_restore: int = 0,
        # Scrolls & Elixirs
        max_health_bonus: int = 0,
        dexterity_bonus: int = 0,
        strength_bonus: int = 0,
        is_temporary: bool = False,
        duration_turns: int = 0,
        # Weapon
        weapon_strength: int = 0,
        # Treasure
        value: int = 0,
        # Key
        key_color: str = "",
    ) -> None:
        self.item_type = item_type
        self.name = name
        self.symbol = symbol if symbol is not None else self.DEFAULT_SYMBOLS[item_type]

        self.health_restore   = health_restore
        self.max_health_bonus = max_health_bonus
        self.dexterity_bonus  = dexterity_bonus
        self.strength_bonus   = strength_bonus
        self.is_temporary     = is_temporary
        self.duration_turns   = duration_turns

        self.weapon_strength  = weapon_strength

        self.value = value
        self.key_color = key_color

    def __repr__(self) -> str:
        return f"Item({self.item_type.value}, '{self.name}')"


# ---------------------------------------------------------------------------
# Factory functions — convenient shortcuts for creating standard item instances
# ---------------------------------------------------------------------------

def make_food(name: str = "Ration", health_restore: int = 20) -> Item:
    return Item(
        item_type=ItemType.FOOD,
        name=name,
        health_restore=health_restore,
    )


def make_scroll(name: str, max_health_bonus: int = 0,
                dexterity_bonus: int = 0, strength_bonus: int = 0) -> Item:
    return Item(
        item_type=ItemType.SCROLL,
        name=name,
        max_health_bonus=max_health_bonus,
        dexterity_bonus=dexterity_bonus,
        strength_bonus=strength_bonus,
        is_temporary=False,
    )


def make_elixir(name: str, max_health_bonus: int = 0,
                dexterity_bonus: int = 0, strength_bonus: int = 0,
                duration_turns: int = 10) -> Item:
    return Item(
        item_type=ItemType.ELIXIR,
        name=name,
        max_health_bonus=max_health_bonus,
        dexterity_bonus=dexterity_bonus,
        strength_bonus=strength_bonus,
        is_temporary=True,
        duration_turns=duration_turns,
    )


def make_weapon(name: str, weapon_strength: int,
                strength_bonus: int = 0) -> Item:
    return Item(
        item_type=ItemType.WEAPON,
        name=name,
        weapon_strength=weapon_strength,
        strength_bonus=strength_bonus,
    )


def make_treasure(name: str = "Gold", value: int = 10) -> Item:
    return Item(
        item_type=ItemType.TREASURE,
        name=name,
        value=value,
    )


def make_key(name: str, key_color: str) -> Item:
    return Item(
        item_type=ItemType.KEY,
        name=name,
        key_color=key_color,
    )