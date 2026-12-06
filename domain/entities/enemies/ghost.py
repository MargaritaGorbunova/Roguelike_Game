"""Ghost enemy - телепортируется, периодически становится невидимым"""

import random
from typing import Tuple, TYPE_CHECKING
from domain.entities.enemy import Enemy, EnemyType

if TYPE_CHECKING:
    from domain.entities.character import Character


class Ghost(Enemy):
    """
    Призрак: высокая ловкость, низкая сила и HP.

    Особенности:
    - Периодически становится невидимым.
    - Телепортируется внутри комнаты.
    - Невидимость снимается при начале боя.
    """

    VISIBILITY_CYCLE = 4

    def __init__(self, position: Tuple[int, int], scale: float = 1.0) -> None:
        super().__init__(
            enemy_type = EnemyType.GHOST,
            position   = position,
            health     = int(15 * scale),
            max_health = int(15 * scale),
            strength   = int(4  * scale),
            dexterity  = int(16 * scale),
            hostility  = 5,
            symbol     = "g",
            color_name = "white",
        )
        self.move_chance    = 0.6
        self.is_visible     = True
        self._turn_counter  = 0

    def tick_visibility(self) -> None:
        if self.is_chasing:
            self.is_visible = True
            return
        self._turn_counter += 1
        if self._turn_counter >= self.VISIBILITY_CYCLE:
            self._turn_counter = 0
            self.is_visible = not self.is_visible

    def start_chasing(self) -> None:
        super().start_chasing()
        self.is_visible = True