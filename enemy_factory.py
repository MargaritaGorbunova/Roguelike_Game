"""Enemy Factory - создаёт врагов с учётом глубины подземелья"""

import random
from typing import Tuple, List

from domain.entities.enemy import EnemyType
from domain.entities.enemies.zombie     import Zombie
from domain.entities.enemies.vampire    import Vampire
from domain.entities.enemies.ghost      import Ghost
from domain.entities.enemies.ogre       import Ogre
from domain.entities.enemies.snake_mage import SnakeMage
from domain.entities.enemies.mimic      import Mimic


class EnemyFactory:
    """
    Создаёт врагов нужного типа с масштабированием статов по уровню.

    Масштабирование:
        scale = 1.0 + (level_number - 1) * SCALE_PER_LEVEL
        Каждые 7 уровней враги примерно на 35% сильнее, чем на уровне 1.

    Веса спауна по тирам (уровни 1-7 / 8-14 / 15-21):
        Ранние уровни: много зомби и призраков, мало вампиров и огров.
        Поздние:       вампиры и огры становятся обычным явлением.
    """

    SCALE_PER_LEVEL = 0.05   # +5% к статам за каждый уровень глубины

    _SPAWN_WEIGHTS = {
        "early": [45, 5,  20, 5,  20, 5],    # уровни 1-7
        "mid":   [25, 15, 20, 15, 20, 10],   # уровни 8-14
        "late":  [15, 25, 15, 25, 15, 15],   # уровни 15-21
    }
    _SPAWN_TYPES = [
        EnemyType.ZOMBIE,
        EnemyType.VAMPIRE,
        EnemyType.GHOST,
        EnemyType.OGRE,
        EnemyType.SNAKE_MAGE,
        EnemyType.MIMIC,
    ]

    # Сколько врагов в одной комнате: (min, max) по тиру
    _ENEMIES_PER_ROOM = {
        "early": (0, 2),
        "mid":   (1, 2),
        "late":  (2, 3),
    }

    def __init__(self, level_number: int, difficulty_bias: int = 0) -> None:
        self.level_number = level_number
        self.difficulty_bias = max(-2, min(2, difficulty_bias))
        self._scale = 1.0 + (level_number - 1) * self.SCALE_PER_LEVEL
        self._tier  = self._get_tier()

    # ------------------------------------------------------------------ #
    #  Публичный API                                                       #
    # ------------------------------------------------------------------ #

    def create(self, enemy_type: EnemyType, position: Tuple[int, int]):
        """Создать конкретный тип врага на позиции pos."""
        creators = {
            EnemyType.ZOMBIE:     Zombie,
            EnemyType.VAMPIRE:    Vampire,
            EnemyType.GHOST:      Ghost,
            EnemyType.OGRE:       Ogre,
            EnemyType.SNAKE_MAGE: SnakeMage,
            EnemyType.MIMIC:      Mimic,
        }
        cls = creators.get(enemy_type)
        if cls is None:
            raise ValueError(f"Неизвестный тип врага: {enemy_type}")
        return cls(position=position, scale=self._scale)

    def create_random(self, position: Tuple[int, int]):
        """Создать случайного врага с учётом весов текущего тира."""
        weights     = self._get_spawn_weights()
        enemy_type, = random.choices(self._SPAWN_TYPES, weights=weights, k=1)
        return self.create(enemy_type, position)

    def enemies_per_room_count(self) -> int:
        """Случайное количество врагов для одной комнаты."""
        lo, hi = self._ENEMIES_PER_ROOM[self._tier]
        if self.difficulty_bias > 0:
            lo += 1
            hi += 1
        elif self.difficulty_bias < 0:
            lo = max(0, lo - 1)
            hi = max(lo, hi - 1)
        return random.randint(lo, hi)

    # ------------------------------------------------------------------ #
    #  Вспомогательное                                                     #
    # ------------------------------------------------------------------ #

    def _get_tier(self) -> str:
        if self.level_number <= 7:
            return "early"
        if self.level_number <= 14:
            return "mid"
        return "late"

    def _get_spawn_weights(self) -> List[int]:
        weights = list(self._SPAWN_WEIGHTS[self._tier])
        bias = self.difficulty_bias
        if bias > 0:
            weights[0] = max(1, weights[0] - 2 * bias)
            weights[2] = max(1, weights[2] - 1 * bias)
            weights[1] += 2 * bias
            weights[3] += 2 * bias
            weights[4] += 1 * bias
            weights[5] += 1 * bias
        elif bias < 0:
            v = abs(bias)
            weights[0] += 2 * v
            weights[2] += 2 * v
            weights[1] = max(1, weights[1] - 2 * v)
            weights[3] = max(1, weights[3] - 2 * v)
            weights[4] = max(1, weights[4] - 1 * v)
            weights[5] = max(1, weights[5] - 1 * v)
        return weights