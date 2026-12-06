"""Player entity - controlled by user"""

from dataclasses import dataclass, field
from typing import List, Optional, Set
from domain.entities.character import Character
from domain.entities.item import Item
import math 

@dataclass
class ActiveEffect:
    """
    Represents a temporary stat bonus from an elixir.

    Attributes:
        stat:       Which stat is affected: "dexterity", "strength", "max_health"
        bonus:      The amount added when the effect was applied.
        turns_left: How many player turns remain before the effect wears off.
        name:       Display name shown in the message when the effect expires.
    """
    stat:       str
    bonus:      int
    turns_left: int
    name:       str


class Player(Character):
    """
    Player class - extends Character with inventory and temporary effects.

    Attributes:
        active_effects: list of currently active elixir effects.
    """

    def __init__(
        self,
        position: tuple[int, int],
        health: int = 100,
        max_health: int = 100,
        strength: int = 10,
        dexterity: int = 10,
    ) -> None:
        super().__init__(
            position=position,
            health=health,
            max_health=max_health,
            strength=strength,
            dexterity=dexterity,
        )
        self.active_effects: List[ActiveEffect] = []
        self.angle = 0.0
        self.keys: Set[str] = set()

    # ------------------------------------------------------------------ #
    #  Applying elixir effects                                             #
    # ------------------------------------------------------------------ #

    def apply_elixir(self, item: Item) -> None:
        """
        Apply a temporary stat boost from an elixir.

        The bonus is added to the stat immediately and recorded in
        active_effects so tick_effects() can remove it later.
        """
        if item.max_health_bonus:
            self.set_max_health(self.max_health + item.max_health_bonus)
            self.active_effects.append(ActiveEffect(
                stat="max_health",
                bonus=item.max_health_bonus,
                turns_left=item.duration_turns,
                name=item.name,
            ))

        if item.dexterity_bonus:
            self.set_dexterity(self.dexterity + item.dexterity_bonus)
            self.active_effects.append(ActiveEffect(
                stat="dexterity",
                bonus=item.dexterity_bonus,
                turns_left=item.duration_turns,
                name=item.name,
            ))

        if item.strength_bonus:
            self.set_strength(self.strength + item.strength_bonus)
            self.active_effects.append(ActiveEffect(
                stat="strength",
                bonus=item.strength_bonus,
                turns_left=item.duration_turns,
                name=item.name,
            ))

    # ------------------------------------------------------------------ #
    #  Ticking effects each turn                                           #
    # ------------------------------------------------------------------ #

    def tick_effects(self) -> List[str]:
        """
        Advance all active effects by one turn.

        For each effect that expires this tick:
        - The bonus is subtracted from the relevant stat.
        - If max_health drops and current health falls to 0 or below,
          health is clamped to 1 (per the game spec).

        Returns:
            A list of human-readable messages for every effect that
            expired this turn (empty list if nothing expired).
        """
        expired_messages: List[str] = []
        still_active:     List[ActiveEffect] = []

        for effect in self.active_effects:
            effect.turns_left -= 1

            if effect.turns_left > 0:
                still_active.append(effect)
                continue

            # Effect has expired — roll back the bonus
            if effect.stat == "max_health":
                new_max = self.max_health - effect.bonus
                # set_max_health handles the HP clamp and the floor-at-1 rule
                self.set_max_health(new_max)

            elif effect.stat == "dexterity":
                self.set_dexterity(self.dexterity - effect.bonus)

            elif effect.stat == "strength":
                self.set_strength(self.strength - effect.bonus)

            # Per spec: if HP drops to 0 after max_health decrease, set to 1
            if self.health <= 0:
                self.health = 1

            expired_messages.append(
                f"Эффект «{effect.name}» закончился ({effect.stat} -{effect.bonus})."
            )

        self.active_effects = still_active
        return expired_messages

    # ------------------------------------------------------------------ #
    #  Convenience                                                         #
    # ------------------------------------------------------------------ #

    def get_active_effects(self) -> List[ActiveEffect]:
        """Return the list of currently active effects (read-only view)."""
        return self.active_effects

    def get_angle(self) -> float:
        """Вернуть угол поворота"""
        return self.angle
    
    def set_angle(self, angle: float) -> None:
        """Установить угол поворота"""
        self.angle = angle % (2 * math.pi)
    
    def rotate(self, delta: float) -> None:
        """Повернуть игрока на delta радиан"""
        self.angle = (self.angle + delta) % (2 * math.pi)

    def add_key(self, key_color: str) -> bool:
        if not key_color:
            return False
        self.keys.add(key_color)
        return True

    def has_key(self, key_color: str) -> bool:
        return key_color in self.keys

    def use_key(self, key_color: str) -> bool:
        if key_color in self.keys:
            self.keys.remove(key_color)
            return True
        return False