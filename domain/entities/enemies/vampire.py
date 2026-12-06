"""Vampire enemy - первый удар всегда промах; крадёт max HP"""

from typing import Tuple, TYPE_CHECKING
from domain.entities.enemy import Enemy, EnemyType

if TYPE_CHECKING:
    from domain.entities.character import Character


class Vampire(Enemy):
    """
    Вампир: высокая ловкость и HP, средняя сила.

    Особенности:
    - Первая атака игрока по вампиру всегда промахивается.
    - При успешном ударе вампир крадёт 2 единицы max HP у игрока.
    """

    MAX_HEALTH_DRAIN = 2

    def __init__(self, position: Tuple[int, int], scale: float = 1.0) -> None:
        super().__init__(
            enemy_type = EnemyType.VAMPIRE,
            position   = position,
            health     = int(35 * scale),
            max_health = int(35 * scale),
            strength   = int(9  * scale),
            dexterity  = int(14 * scale),
            hostility  = 10,
            symbol     = "v",
            color_name = "red",
        )
        self.move_chance     = 0.8
        self._first_hit_used = False

    def before_receive_hit(self, attacker: "Character") -> bool:
        if not self._first_hit_used:
            self._first_hit_used = True
            return False
        return True

    def on_hit_player(self, player: "Character") -> str:
        new_max = player.get_max_health() - self.MAX_HEALTH_DRAIN
        player.set_max_health(new_max)
        return f"Вампир высасывает {self.MAX_HEALTH_DRAIN} макс. HP!"