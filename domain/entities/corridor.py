"""Corridor entity - connects two rooms"""

from typing import List, Tuple


class Corridor:
    """
    Corridor represents a walkable path between rooms.
    
    Attributes:
        start: (x, y) starting position
        end: (x, y) ending position
        path: list of (x, y) coordinates that make up the corridor
    """
    
    def __init__(
        self,
        start: Tuple[int, int],
        end: Tuple[int, int],
        path: List[Tuple[int, int]]
    ) -> None:
        """Initialize corridor with start, end, and path"""
        self.start = start
        self.end = end
        self.path = path
    
    def contains_point(self, x: int, y: int) -> bool:
        """Check if a point (x, y) is on this corridor"""
        return (x, y) in self.path
    
    def get_path(self) -> List[Tuple[int, int]]:
        """Return the corridor path as list of coordinates"""
        return self.path