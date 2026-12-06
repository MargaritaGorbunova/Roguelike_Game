"""Fog of War Service - управляет видимостью карты"""

import math
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from domain.entities.level import Level
    from domain.entities.player import Player


class FogOfWarService:
    """
    Обновляет состояние тумана войны после каждого хода игрока.

    Логика:
    - Текущая комната игрока всегда открыта полностью.
    - Ray casting из позиции игрока во все стороны — работает всегда,
      и в комнате и в коридоре. Позволяет заглядывать в коридоры из
      комнаты и в комнаты из коридора через алгоритм Брезенхема.
    """

    VISION_RADIUS = 8

    def update(level: "Level", player: "Player") -> None:
        px, py = player.get_position()

        level.currently_visible.clear()

        current_room = None
        for room in level.rooms:
            if room.contains_point(px, py):
                current_room = room
                break

        if current_room is not None:
            level.explored_rooms.add(current_room)

        FogOfWarService._cast_rays(level, px, py)

    def _cast_rays(level: "Level", px: int, py: int) -> None:
        num_rays = 360
        for i in range(num_rays):
            angle = (2 * math.pi * i) / num_rays
            dx = math.cos(angle)
            dy = math.sin(angle)

            end_x = px + int(round(dx * FogOfWarService.VISION_RADIUS))
            end_y = py + int(round(dy * FogOfWarService.VISION_RADIUS))

            FogOfWarService._trace_ray(level, px, py, end_x, end_y)

    def _trace_ray(
        level: "Level",
        x0: int, y0: int,
        x1: int, y1: int,
    ) -> None:
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x1 > x0 else -1
        sy = 1 if y1 > y0 else -1
        err = dx - dy

        x, y = x0, y0

        while True:
            level.explored_corridors.add((x, y))
            level.currently_visible.add((x, y))

            if x == x1 and y == y1:
                break

            if not (0 <= x < level.width and 0 <= y < level.height):
                break

            if level.is_wall(x, y) and (x, y) != (x0, y0):
                break

            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy