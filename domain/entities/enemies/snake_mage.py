"""Snake Mage enemy - движется по диагонали, усыпляет игрока"""

import random
from typing import Tuple, TYPE_CHECKING
from domain.entities.enemy import Enemy, EnemyType

if TYPE_CHECKING:
    from domain.entities.character import Character


class SnakeMage(Enemy):
    """
    Змей-маг: очень высокая ловкость, высокая агрессия.

    Особенности:
    - Движется по диагонали, постоянно меняя направление.
    - Каждый успешный удар имеет шанс усыпить игрока на 1 ход.
    """

    SLEEP_CHANCE  = 0.25
    DIAGONAL_DIRS = [(1, 1), (1, -1), (-1, 1), (-1, -1)]

    def __init__(self, position: Tuple[int, int], scale: float = 1.0) -> None:
        super().__init__(
            enemy_type = EnemyType.SNAKE_MAGE,
            position   = position,
            health     = int(25 * scale),
            max_health = int(25 * scale),
            strength   = int(7  * scale),
            dexterity  = int(18 * scale),
            hostility  = 9,
            symbol     = "s",
            color_name = "white",
        )
        self.move_chance  = 0.9
        self.diagonal_dir: Tuple[int, int] = random.choice(self.DIAGONAL_DIRS)

    def switch_direction(self) -> None:
        others = [d for d in self.DIAGONAL_DIRS if d != self.diagonal_dir]
        self.diagonal_dir = random.choice(others)

    def on_hit_player(self, player: "Character") -> str:
        if random.random() < self.SLEEP_CHANCE:
            player.is_asleep   = True
            player.sleep_turns = 1
            return "Змей-маг усыпил тебя!"
        return ""