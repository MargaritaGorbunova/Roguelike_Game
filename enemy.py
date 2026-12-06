"""Enemy entity - base class for all enemy types"""

from enum import Enum
from typing import Tuple, Optional, TYPE_CHECKING
from domain.entities.character import Character

if TYPE_CHECKING:
    from domain.entities.room import Room


class EnemyType(Enum):
    ZOMBIE     = "zombie"
    VAMPIRE    = "vampire"
    GHOST      = "ghost"
    OGRE       = "ogre"
    SNAKE_MAGE = "snake_mage"
    MIMIC      = "mimic"


ENEMY_BASE_STATS: dict = {
    #                       hp   str  dex  host  sym  color
    EnemyType.ZOMBIE:     (40,   8,   4,   6,   "z", "green"),
    EnemyType.VAMPIRE:    (35,   9,   14,  10,  "v", "red"),
    EnemyType.GHOST:      (15,   4,   16,  5,   "g", "white"),
    EnemyType.OGRE:       (60,   18,  4,   7,   "o", "yellow"),
    EnemyType.SNAKE_MAGE: (25,   7,   18,  9,   "s", "white"),
    EnemyType.MIMIC:      (55,   5,   17,  3,   "m", "white"),
}


class Enemy(Character):
    """
    Base class for all enemy types.

    Атрибуты сверх Character:
        enemy_type:      тип врага (EnemyType)
        hostility:       радиус агрессии в тайлах
        symbol:          символ для рендерера
        color_name:      название цвета для рендерера
        is_chasing:      True, когда враг преследует игрока
        is_returning:    True, когда враг возвращается в свою комнату
                         после того как игрок вышел из зоны агра.
        is_visible:      False — рендерер пропускает спрайт (Ghost).
        move_chance:     Вероятность (0.0–1.0) что враг сделает ход за ход.
                         Определяется в подклассе; по умолчанию 1.0.
        room:            Комната заспауна; присваивается LevelGenerator'ом.
        treasure_reward: Очки золота при смерти врага.
    """

    def __init__(
        self,
        enemy_type: EnemyType,
        position: Tuple[int, int],
        health: int,
        max_health: int,
        strength: int,
        dexterity: int,
        hostility: int,
        symbol: str,
        color_name: str,
    ) -> None:
        super().__init__(
            position=position,
            health=health,
            max_health=max_health,
            strength=strength,
            dexterity=dexterity,
        )
        self.enemy_type   = enemy_type
        self.hostility    = hostility
        self.symbol       = symbol
        self.color_name   = color_name

        self.is_chasing   = False
        self.is_returning = False
        self.is_visible   = True

        # Подкласс переопределяет это значение в своём __init__
        self.move_chance: float = 1.0

        self.room: Optional["Room"] = None

        self.treasure_reward: int = self._calc_treasure_reward()

    # ------------------------------------------------------------------ #
    #  Спец-атаки (переопределяются в подклассах)                         #
    # ------------------------------------------------------------------ #

    def on_hit_player(self, player: "Character") -> str:
        return ""

    def before_receive_hit(self, attacker: "Character") -> bool:
        return True

    # ------------------------------------------------------------------ #
    #  Состояния преследования                                             #
    # ------------------------------------------------------------------ #

    def start_chasing(self) -> None:
        self.is_chasing   = True
        self.is_returning = False

    def stop_chasing(self) -> None:
        """Игрок вышел из зоны агра — начинаем возврат в комнату."""
        self.is_chasing   = False
        self.is_returning = True

    def arrive_home(self) -> None:
        """Враг вернулся в свою комнату — переходим в режим блуждания."""
        self.is_returning = False

    # ------------------------------------------------------------------ #
    #  Вспомогательные                                                     #
    # ------------------------------------------------------------------ #

    def _calc_treasure_reward(self) -> int:
        return (self.max_health // 5) + self.strength + self.dexterity

    def get_hostility(self) -> int:
        return self.hostility

    def __repr__(self) -> str:
        return (
            f"{self.enemy_type.value.capitalize()}"
            f"(hp={self.health}/{self.max_health}, pos={self.position})"
        )