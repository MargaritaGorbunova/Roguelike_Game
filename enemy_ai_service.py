"""Enemy AI Service - обработка ходов врагов"""

import random
from collections import deque
from typing import Dict, List, Optional, Set, Tuple, TYPE_CHECKING

from domain.services.combat_service import CombatService

if TYPE_CHECKING:
    from domain.entities.enemy import Enemy
    from domain.entities.level import Level
    from domain.entities.player import Player


class EnemyAIService:
    """
    Обрабатывает ход каждого врага на уровне.

    Состояния врага и переходы между ними:

        WANDERING  →  CHASING   : игрок вошёл в ту же комнату и dist <= hostility
        CHASING    →  RETURNING : игрок вышел из зоны агра (dist > hostility)
        RETURNING  →  WANDERING : враг добрался до своей комнаты
        Любое      →  CHASING   : игрок снова в зоне агра

    move_chance:
        Перед каждым ходом бросаем random.random(). Если результат больше
        move_chance врага — он пропускает ход. Это делает медленных врагов
        (зомби, огр) реально медленнее игрока.

    Коллизии:
        Занятые позиции собираются в set в начале хода и обновляются после
        каждого шага. Последовательная обработка исключает race condition.
        Враги не занимают одну клетку ни при каком режиме движения.
    """

    ORTHOGONAL = [(0, -1), (0, 1), (-1, 0), (1, 0)]

    @staticmethod
    def process_turn(level: "Level", player: "Player") -> List[str]:
        """
        Дать каждому живому врагу сделать ход.

        Returns:
            Список сообщений для отображения в UI.
        """
        messages: List[str] = []
        px, py = player.get_position()

        occupied: Set[Tuple[int, int]] = {
            e.get_position() for e in level.get_all_enemies() if e.is_alive()
        }

        for enemy in list(level.get_all_enemies()):
            if not enemy.is_alive():
                continue

            # --- Специальные тики (призрак, огр) ---
            EnemyAIService._special_tick(enemy)

            ex, ey = enemy.get_position()
            dist   = abs(px - ex) + abs(py - ey)

            # --- Переключение состояния ---
            # Агр — только если игрок в той же комнате и в радиусе hostility
            player_in_same_room = (
                enemy.room is not None and enemy.room.contains_point(px, py)
            )

            if not enemy.is_chasing and player_in_same_room and dist <= enemy.hostility:
                enemy.start_chasing()
            elif enemy.is_chasing and (dist > enemy.hostility):
                enemy.stop_chasing()   # → is_returning = True

            # --- Атака если рядом ---
            if dist == 1:
                # Контакт с игроком всегда начинает преследование.
                # Это важно для Ghost: он может быть невидим и не в режиме
                # chasing, но при столкновении должен стать видимым.
                if not enemy.is_chasing:
                    enemy.start_chasing()

                result = CombatService.resolve_attack(attacker=enemy, defender=player)
                if result.hit:
                    messages.append(
                        f"{enemy.enemy_type.value.capitalize()} бьёт тебя на {result.damage} урона!"
                    )
                    if result.special_message:
                        messages.append(result.special_message)
                    EnemyAIService._ogre_after_attack(enemy)
                else:
                    messages.append(
                        f"{enemy.enemy_type.value.capitalize()} промахивается!"
                    )
                continue  # ход потрачен на атаку

            # --- Проверка move_chance ---
            if random.random() > enemy.move_chance:
                continue  # враг пропускает ход

            # --- Движение ---
            new_pos = EnemyAIService._choose_move(enemy, level, player, occupied)

            if new_pos is not None and new_pos != (ex, ey):
                occupied.discard((ex, ey))
                enemy.set_position(new_pos[0], new_pos[1])
                occupied.add(new_pos)

                # Проверяем, добрался ли враг до своей комнаты
                if enemy.is_returning and enemy.room is not None:
                    nx, ny = new_pos
                    if enemy.room.contains_point(nx, ny):
                        enemy.arrive_home()

        return messages

    # ------------------------------------------------------------------ #
    #  Специальные тики                                                    #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _special_tick(enemy: "Enemy") -> None:
        from domain.entities.enemies.ghost import Ghost
        from domain.entities.enemies.ogre  import Ogre

        if isinstance(enemy, Ghost):
            enemy.tick_visibility()

        if isinstance(enemy, Ogre) and enemy.is_resting:
            enemy.after_rest()

    @staticmethod
    def _ogre_after_attack(enemy: "Enemy") -> None:
        from domain.entities.enemies.ogre import Ogre
        if isinstance(enemy, Ogre):
            enemy.after_attack()

    # ------------------------------------------------------------------ #
    #  Выбор хода                                                          #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _choose_move(
        enemy:    "Enemy",
        level:    "Level",
        player:   "Player",
        occupied: Set[Tuple[int, int]],
    ) -> Optional[Tuple[int, int]]:
        from domain.entities.enemies.ogre       import Ogre
        from domain.entities.enemies.ghost      import Ghost
        from domain.entities.enemies.snake_mage import SnakeMage

        # Огр пропускает ход во время отдыха
        if isinstance(enemy, Ogre) and enemy.is_resting:
            return None

        # Возврат в комнату — BFS к центру родной комнаты
        if enemy.is_returning:
            return EnemyAIService._return_home_move(enemy, level, occupied)

        # Преследование — BFS к игроку
        if enemy.is_chasing:
            return EnemyAIService._chase_move(enemy, level, player, occupied)

        # Блуждание — тип-специфичный паттерн
        if isinstance(enemy, Ghost):
            return EnemyAIService._ghost_wander(enemy, level, occupied)
        if isinstance(enemy, SnakeMage):
            return EnemyAIService._snake_mage_wander(enemy, level, occupied)
        if isinstance(enemy, Ogre):
            return EnemyAIService._ogre_wander(enemy, level, occupied)

        return EnemyAIService._random_wander(enemy, level, occupied)

    # ------------------------------------------------------------------ #
    #  Преследование — BFS к игроку                                        #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _chase_move(
        enemy:    "Enemy",
        level:    "Level",
        player:   "Player",
        occupied: Set[Tuple[int, int]],
    ) -> Optional[Tuple[int, int]]:
        """BFS с перемешиванием направлений — путь оптимальный, но непредсказуемый."""
        start = enemy.get_position()
        goal  = player.get_position()

        if start == goal:
            return None

        queue:   deque                                              = deque([start])
        visited: Set[Tuple[int, int]]                              = {start}
        parent:  Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {start: None}

        while queue:
            cx, cy = queue.popleft()

            dirs = list(EnemyAIService.ORTHOGONAL)
            random.shuffle(dirs)

            for dx, dy in dirs:
                nx, ny = cx + dx, cy + dy
                npos   = (nx, ny)

                if npos in visited:
                    continue
                if not level.is_walkable(nx, ny):
                    continue
                if npos in occupied and npos != goal:
                    continue

                visited.add(npos)
                parent[npos] = (cx, cy)

                if npos == goal:
                    return EnemyAIService._reconstruct_first_step(parent, start, goal)

                queue.append(npos)

        return None  # пути нет

    # ------------------------------------------------------------------ #
    #  Возврат в комнату — BFS к центру родной комнаты                    #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _return_home_move(
        enemy:    "Enemy",
        level:    "Level",
        occupied: Set[Tuple[int, int]],
    ) -> Optional[Tuple[int, int]]:
        """BFS к центру родной комнаты. Если уже внутри — arrive_home()."""
        if enemy.room is None:
            enemy.arrive_home()
            return None

        start = enemy.get_position()
        goal  = enemy.room.get_center()

        if enemy.room.contains_point(start[0], start[1]):
            enemy.arrive_home()
            return None

        if start == goal:
            enemy.arrive_home()
            return None

        queue:   deque                                              = deque([start])
        visited: Set[Tuple[int, int]]                              = {start}
        parent:  Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {start: None}

        while queue:
            cx, cy = queue.popleft()

            dirs = list(EnemyAIService.ORTHOGONAL)
            random.shuffle(dirs)

            for dx, dy in dirs:
                nx, ny = cx + dx, cy + dy
                npos   = (nx, ny)

                if npos in visited:
                    continue
                if not level.is_walkable(nx, ny):
                    continue
                if npos in occupied and npos != goal:
                    continue

                visited.add(npos)
                parent[npos] = (cx, cy)

                if npos == goal:
                    return EnemyAIService._reconstruct_first_step(parent, start, goal)

                queue.append(npos)

        return None

    @staticmethod
    def _reconstruct_first_step(
        parent: Dict[Tuple[int, int], Optional[Tuple[int, int]]],
        start:  Tuple[int, int],
        goal:   Tuple[int, int],
    ) -> Tuple[int, int]:
        node = goal
        while parent[node] != start:
            node = parent[node]  # type: ignore[assignment]
        return node

    # ------------------------------------------------------------------ #
    #  Паттерны блуждания                                                  #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _random_wander(
        enemy:    "Enemy",
        level:    "Level",
        occupied: Set[Tuple[int, int]],
    ) -> Optional[Tuple[int, int]]:
        ex, ey = enemy.get_position()
        dirs   = list(EnemyAIService.ORTHOGONAL)
        random.shuffle(dirs)

        for dx, dy in dirs:
            nx, ny = ex + dx, ey + dy
            if EnemyAIService._valid_wander_tile(enemy, level, nx, ny, occupied):
                return (nx, ny)

        return None

    @staticmethod
    def _ghost_wander(
        enemy:    "Enemy",
        level:    "Level",
        occupied: Set[Tuple[int, int]],
    ) -> Optional[Tuple[int, int]]:
        if enemy.room is None:
            return EnemyAIService._random_wander(enemy, level, occupied)

        room = enemy.room
        candidates = [
            (x, y)
            for x in range(room.x, room.x + room.width)
            for y in range(room.y, room.y + room.height)
            if (x, y) not in occupied and (x, y) != enemy.get_position()
        ]

        return random.choice(candidates) if candidates else None

    @staticmethod
    def _snake_mage_wander(
        enemy:    "Enemy",
        level:    "Level",
        occupied: Set[Tuple[int, int]],
    ) -> Optional[Tuple[int, int]]:
        ex, ey = enemy.get_position()
        dx, dy = enemy.diagonal_dir  # type: ignore[attr-defined]

        nx, ny = ex + dx, ey + dy
        if EnemyAIService._valid_wander_tile(enemy, level, nx, ny, occupied):
            return (nx, ny)

        enemy.switch_direction()  # type: ignore[attr-defined]
        dx, dy = enemy.diagonal_dir  # type: ignore[attr-defined]
        nx, ny = ex + dx, ey + dy

        if EnemyAIService._valid_wander_tile(enemy, level, nx, ny, occupied):
            return (nx, ny)

        return None

    @staticmethod
    def _ogre_wander(
        enemy:    "Enemy",
        level:    "Level",
        occupied: Set[Tuple[int, int]],
    ) -> Optional[Tuple[int, int]]:
        ex, ey     = enemy.get_position()
        move_speed: int = enemy.move_speed  # type: ignore[attr-defined]

        dirs = list(EnemyAIService.ORTHOGONAL)
        random.shuffle(dirs)

        for dx, dy in dirs:
            cx, cy = ex, ey

            for _ in range(move_speed):
                nx, ny = cx + dx, cy + dy
                if not EnemyAIService._valid_wander_tile(enemy, level, nx, ny, occupied):
                    cx, cy = ex, ey
                    break
                cx, cy = nx, ny

            if (cx, cy) != (ex, ey):
                return (cx, cy)

        return None

    # ------------------------------------------------------------------ #
    #  Вспомогательные проверки                                            #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _valid_wander_tile(
        enemy:    "Enemy",
        level:    "Level",
        x:        int,
        y:        int,
        occupied: Set[Tuple[int, int]],
    ) -> bool:
        if not level.is_walkable(x, y):
            return False
        if (x, y) in occupied:
            return False
        if enemy.room is not None and not enemy.room.contains_point(x, y):
            return False
        return True