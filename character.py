"""Character entity - base class for player and enemies"""

from typing import Optional, Tuple
from domain.entities.backpack import Backpack
from domain.entities.item import Item, ItemType


class Character:
    """
    Base character class with common attributes.

    Attributes:
        position:    (x, y) coordinates on the map
        health:      current health points
        max_health:  maximum health points
        strength:    base damage attribute
        dexterity:   hit chance attribute
        backpack:    item storage (only meaningful for Player, but kept
                     here so combat logic can call get_equipped_weapon()
                     on any Character without isinstance checks)
    """

    def __init__(
        self,
        position: Tuple[int, int],
        health: int,
        max_health: int,
        strength: int,
        dexterity: int
    ) -> None:
        """Initialize character with base attributes"""
        self.position   = position
        self.health     = health
        self.max_health = max_health
        self.strength   = strength
        self.dexterity  = dexterity
        self.backpack   = Backpack()

    # ------------------------------------------------------------------ #
    #  Position                                                            #
    # ------------------------------------------------------------------ #

    def get_position(self) -> Tuple[int, int]:
        """Return current position as (x, y) tuple"""
        return self.position

    def set_position(self, x: int, y: int) -> None:
        """Update character position"""
        self.position = (x, y)

    # ------------------------------------------------------------------ #
    #  Health                                                              #
    # ------------------------------------------------------------------ #

    def get_health(self) -> int:
        """Return current health"""
        return self.health

    def set_health(self, value: int) -> None:
        """Set health (clamped to 0 - max_health)"""
        self.health = max(0, min(value, self.max_health))

    def get_max_health(self) -> int:
        """Return maximum health"""
        return self.max_health

    def set_max_health(self, value: int) -> None:
        """
        Set maximum health and adjust current health accordingly.

        Three cases from the game rules:
        - Increase (scroll / elixir):  current HP rises by the same delta,
          capped at the new maximum.
        - Decrease (vampire attack):   current HP falls by the same delta,
          but is never allowed to drop below 1 so the game continues.
        - No change:                   nothing happens.
        """
        new_max = max(1, value)
        delta   = new_max - self.max_health

        self.max_health = new_max

        if delta > 0:
            self.health = min(self.health + delta, self.max_health)
        elif delta < 0:
            self.health = max(1, self.health + delta)

    def is_alive(self) -> bool:
        """Check if character is alive (health > 0)"""
        return self.health > 0

    def take_damage(self, amount: int) -> int:
        """
        Apply damage to character.

        Returns:
            Actual damage taken
        """
        self.health = max(0, self.health - amount)
        return amount

    def heal(self, amount: int) -> int:
        """
        Heal character up to max_health.

        Returns:
            Actual amount healed
        """
        old_health  = self.health
        self.health = min(self.max_health, self.health + amount)
        return self.health - old_health

    # ------------------------------------------------------------------ #
    #  Strength & dexterity                                                #
    # ------------------------------------------------------------------ #

    def get_strength(self) -> int:
        """Return base strength attribute"""
        return self.strength

    def set_strength(self, value: int) -> None:
        """Set base strength attribute"""
        self.strength = value

    def get_dexterity(self) -> int:
        """Return dexterity attribute"""
        return self.dexterity

    def set_dexterity(self, value: int) -> None:
        """Set dexterity attribute"""
        self.dexterity = value

    # ------------------------------------------------------------------ #
    #  Weapon shortcuts (delegate to backpack)                             #
    # ------------------------------------------------------------------ #

    def get_equipped_weapon(self) -> Optional[Item]:
        """Return currently equipped weapon (None if unarmed)."""
        return self.backpack.get_equipped_weapon()

    def get_effective_strength(self) -> int:
        """
        Return total strength used in damage calculations.

        effective_strength = base strength
                           + equipped weapon's weapon_strength (if any)

        This is the single value combat logic should use — it never needs
        to reach into the backpack or weapon directly.
        """
        weapon = self.get_equipped_weapon()
        bonus  = weapon.weapon_strength if weapon is not None else 0
        return self.strength + bonus

    # ------------------------------------------------------------------ #
    #  Item pickup shortcut                                                #
    # ------------------------------------------------------------------ #

    def pick_up(self, item: Item) -> bool:
        """
        Try to add an item to the backpack.

        Returns:
            True  if picked up successfully.
            False if the relevant slot is full.
        """
        return self.backpack.add_item(item)