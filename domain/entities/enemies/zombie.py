"""Zombie enemy - танк с высоким HP, низкой ловкостью"""

from typing import Tuple
from domain.entities.enemy import Enemy, EnemyType


class Zombie(Enemy):
    """
    Зомби: низкая ловкость, средняя сила и агрессия, высокое HP.
    Нет спец-атак — самый «честный» враг, используется для обучения игрока.
    Ходит прямолинейно, не имеет особого паттерна движения.
    """

    def __init__(self, position: Tuple[int, int], scale: float = 1.0) -> None:
        super().__init__(
            enemy_type = EnemyType.ZOMBIE,
            position   = position,
            health     = int(40 * scale),
            max_health = int(40 * scale),
            strength   = int(8  * scale),
            dexterity  = 4,
            hostility  = 6,
            symbol     = "z",
            color_name = "green",
        )
        self.move_chance = 0.5