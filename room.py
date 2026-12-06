"""Room entity - rectangular area on the map"""

import random
from typing import Tuple


class Room:
    """
    Room represents a rectangular walkable area on the map.
    
    Attributes:
        x: left edge x coordinate
        y: top edge y coordinate
        width: room width in tiles
        height: room height in tiles
    """
    
    def __init__(
        self,
        x: int,
        y: int,
        width: int,
        height: int
    ) -> None:
        """Initialize room with position and dimensions"""
        self.x = x
        self.y = y
        self.width = width
        self.height = height
    
    def get_center(self) -> Tuple[int, int]:
        """Return center coordinates of the room"""
        center_x = self.x + self.width // 2
        center_y = self.y + self.height // 2
        return (center_x, center_y)
    
    def get_wall_point(self, side: str) -> Tuple[int, int]:
        """
        Return a random non-corner point just outside the given wall.

        The point is placed 1 tile outside the room boundary so that
        corridors never overlap with room tiles (including corners).

        Args:
            side: "top", "bottom", "left" or "right"

        Returns:
            (x, y) point just outside the wall, not adjacent to a corner
        """
        if side == "top":
            x = random.randint(self.x + 1, self.x + self.width - 2)
            return (x, self.y - 1)
        elif side == "bottom":
            x = random.randint(self.x + 1, self.x + self.width - 2)
            return (x, self.y + self.height)
        elif side == "left":
            y = random.randint(self.y + 1, self.y + self.height - 2)
            return (self.x - 1, y)
        elif side == "right":
            y = random.randint(self.y + 1, self.y + self.height - 2)
            return (self.x + self.width, y)
        else:
            return self.get_center()

    def contains_point(self, x: int, y: int) -> bool:
        """Check if a point (x, y) is inside this room"""
        return (
            self.x <= x < self.x + self.width and
            self.y <= y < self.y + self.height
        )
    
    def get_bounds(self) -> Tuple[int, int, int, int]:
        """Return room bounds as (x1, y1, x2, y2)"""
        return (self.x, self.y, self.x + self.width, self.y + self.height)