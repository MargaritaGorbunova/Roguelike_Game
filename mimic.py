from typing import Tuple
from domain.entities.enemy import Enemy, EnemyType


class Mimic(Enemy):
    def __init__(self, position: Tuple[int, int], scale: float = 1.0) -> None:
        super().__init__(
            enemy_type=EnemyType.MIMIC,
            position=position,
            health=int(55 * scale),
            max_health=int(55 * scale),
            strength=int(5 * scale),
            dexterity=int(17 * scale),
            hostility=3,
            symbol="m",
            color_name="white",
        )
        self.move_chance = 0.75
