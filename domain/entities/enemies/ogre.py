"""Ogre enemy - движется по 2 тайла, отдыхает после атаки, гарантированный контрудар"""

from typing import Tuple, TYPE_CHECKING
from domain.entities.enemy import Enemy, EnemyType

if TYPE_CHECKING:
    from domain.entities.character import Character


class Ogre(Enemy):
    """
    Огр: очень высокая сила и HP, низкая ловкость.

    Особенности:
    - Движется по 2 тайла за ход.
    - После атаки отдыхает 1 ход.
    - После отдыха следует гарантированный контрудар.
    """

    def __init__(self, position: Tuple[int, int], scale: float = 1.0) -> None:
        super().__init__(
            enemy_type = EnemyType.OGRE,
            position   = position,
            health     = int(60 * scale),
            max_health = int(60 * scale),
            strength   = int(18 * scale),
            dexterity  = 4,
            hostility  = 7,
            symbol     = "o",
            color_name = "yellow",
        )
        self.move_chance             = 0.4
        self.move_speed              = 2
        self.is_resting              = False
        self.pending_counter_attack  = False

    def after_attack(self) -> None:
        self.is_resting             = True
        self.pending_counter_attack = False

    def after_rest(self) -> None:
        self.is_resting             = False
        self.pending_counter_attack = True