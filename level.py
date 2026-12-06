"""Level entity - represents a dungeon floor"""

import random
from typing import Dict, List, Set, Tuple, Optional, TYPE_CHECKING
from domain.entities.room import Room
from domain.entities.corridor import Corridor
from domain.entities.item import Item

if TYPE_CHECKING:
    from domain.entities.enemy import Enemy


class Level:
    """
    Level represents a single dungeon floor with rooms and corridors.

    Attributes:
        level_number: depth level (1-21)
        width:        map width in tiles
        height:       map height in tiles
        rooms:        list of Room objects
        corridors:    list of Corridor objects
        start_room:   room where player starts
        exit_room:    room with exit to next level
        exit_pos:     exact tile of the exit portal
        items:        dict mapping (x, y) → Item for every item on the floor
        enemies:      list of all Enemy objects currently on this level

        explored_rooms:     set of Room objects the player has visited
        explored_corridors: set of (x, y) tiles visible from corridors
        fog_enabled:        if False — туман отключён (режим отладки)
    """

    # Map symbols for rendering
    TILE_WALL     = "#"
    TILE_FLOOR    = "."
    TILE_CORRIDOR = "+"
    TILE_DOOR     = "="
    TILE_EMPTY    = "░"   # open space far from any room or corridor

    def __init__(
        self,
        level_number: int,
        width: int = 80,
        height: int = 36
    ) -> None:
        """Initialize level with dimensions"""
        self.level_number = level_number
        self.width  = width
        self.height = height
        self.rooms:     List[Room]     = []
        self.corridors: List[Corridor] = []
        self.start_room: Optional[Room]            = None
        self.exit_room:  Optional[Room]            = None
        self.exit_pos:   Optional[Tuple[int, int]] = None
        self.currently_visible: Set[Tuple[int, int]] = set()

        # Items lying on the floor: position → Item
        self.items: Dict[Tuple[int, int], Item] = {}

        # Enemies on this level
        self.enemies: List["Enemy"] = []
        self.locked_doors: Dict[Tuple[int, int], str] = {}

        # ------------------------------------------------------------------ #
        #  Fog of War state                                                    #
        # ------------------------------------------------------------------ #

        # Комнаты, которые игрок уже посещал
        self.explored_rooms: Set[Room] = set()

        # Тайлы коридоров, которые попали в зону видимости ray casting
        self.explored_corridors: Set[Tuple[int, int]] = set()

        # False = режим отладки: туман полностью отключён
        self.fog_enabled: bool = True

    # ------------------------------------------------------------------ #
    #  Structure                                                           #
    # ------------------------------------------------------------------ #

    def add_room(self, room: Room) -> None:
        """Add a room to the level"""
        self.rooms.append(room)

    def add_corridor(self, corridor: Corridor) -> None:
        """Add a corridor to the level"""
        self.corridors.append(corridor)

    def set_start_room(self, room: Room) -> None:
        """Set the starting room for this level"""
        self.start_room = room

    def set_exit_room(self, room: Room) -> None:
        """Set the exit room and fix the exit portal position at its center"""
        self.exit_room = room
        self.exit_pos  = room.get_center()

    # ------------------------------------------------------------------ #
    #  Fog of War helpers                                                  #
    # ------------------------------------------------------------------ #

    def is_tile_visible(self, x: int, y: int, player_room: Optional[Room]) -> bool:
        """
        Определяет, должен ли тайл (x, y) быть виден рендереру.

        Правила:
        - fog_enabled = False → всё видно.
        - Тайл в текущей комнате игрока → видно.
        - Тайл в explored_corridors → видно.
        - Тайл принадлежит исследованной комнате → видно (но рендерер
          покажет только стены — логика в самом рендерере).
        - Иначе → не видно.
        """
        if not self.fog_enabled:
            return True

        # Текущая комната игрока + 1 тайл вокруг (стены и проходы)
        if player_room is not None:
            if (
                player_room.x - 1 <= x <= player_room.x + player_room.width and
                player_room.y - 1 <= y <= player_room.y + player_room.height
            ):
                return True

        # Тайл попал в луч ray casting из коридора
        if (x, y) in self.explored_corridors:
            return True

        # Тайл принадлежит ранее исследованной комнате (+ её стены)
        for room in self.explored_rooms:
            if (
                room.x - 1 <= x <= room.x + room.width and
                room.y - 1 <= y <= room.y + room.height
            ):
                return True

        return False


    def get_player_room(self, px: int, py: int) -> Optional[Room]:
        """Вернуть комнату, в которой стоит игрок, или None."""
        for room in self.rooms:
            if room.contains_point(px, py):
                return room
        return None

    # ------------------------------------------------------------------ #
    #  Enemy management                                                    #
    # ------------------------------------------------------------------ #

    def add_enemy(self, enemy: "Enemy") -> None:
        """Add an enemy to the level."""
        self.enemies.append(enemy)

    def remove_enemy(self, enemy: "Enemy") -> None:
        """Remove a dead enemy from the level."""
        self.enemies.remove(enemy)

    def get_enemy_at(self, x: int, y: int) -> Optional["Enemy"]:
        """Return the enemy standing on tile (x, y), or None."""
        for enemy in self.enemies:
            ex, ey = enemy.get_position()
            if ex == x and ey == y:
                return enemy
        return None

    def get_all_enemies(self) -> List["Enemy"]:
        """Return all living enemies on this level."""
        return self.enemies

    # ------------------------------------------------------------------ #
    #  Item management                                                     #
    # ------------------------------------------------------------------ #

    def place_item(self, item: Item, x: int, y: int) -> bool:
        """
        Place an item on the floor at (x, y).

        One tile can hold only one item at a time.

        Returns:
            True  if placed successfully.
            False if the tile is already occupied by another item.
        """
        if (x, y) in self.items:
            return False
        self.items[(x, y)] = item
        return True

    def get_item_at(self, x: int, y: int) -> Optional[Item]:
        """Return the item at (x, y), or None if the tile is empty."""
        return self.items.get((x, y))

    def remove_item_at(self, x: int, y: int) -> Optional[Item]:
        """
        Remove and return the item at (x, y).

        Returns:
            The removed Item, or None if there was nothing there.
        """
        return self.items.pop((x, y), None)

    def get_all_items(self) -> Dict[Tuple[int, int], Item]:
        """Return the full items dict (position → Item)."""
        return self.items

    def add_locked_door(self, x: int, y: int, color: str) -> None:
        self.locked_doors[(x, y)] = color

    def unlock_door(self, x: int, y: int) -> bool:
        if (x, y) in self.locked_doors:
            del self.locked_doors[(x, y)]
            return True
        return False

    def is_locked_door(self, x: int, y: int) -> bool:
        return (x, y) in self.locked_doors

    def get_locked_door_color(self, x: int, y: int) -> Optional[str]:
        return self.locked_doors.get((x, y))

    def find_free_tile_in_room(self, room: Room) -> Optional[Tuple[int, int]]:
        """
        Return a random walkable tile inside a room that is not already
        occupied by an item, an enemy, or the exit portal.

        Tries up to 200 random positions before giving up.

        Returns:
            (x, y) or None if no free tile was found.
        """
        occupied = set(self.items.keys())
        occupied.update(e.get_position() for e in self.enemies)
        if self.exit_pos:
            occupied.add(self.exit_pos)

        for _ in range(200):
            x = random.randint(room.x, room.x + room.width  - 1)
            y = random.randint(room.y, room.y + room.height - 1)
            if (x, y) not in occupied:
                return (x, y)
        return None

    # ------------------------------------------------------------------ #
    #  Tile queries                                                        #
    # ------------------------------------------------------------------ #

    def is_walkable(self, x: int, y: int) -> bool:
        """Check if a tile at (x, y) is walkable (floor or corridor)"""
        if x < 0 or x >= self.width or y < 0 or y >= self.height:
            return False
        if self.is_locked_door(x, y):
            return False

        for room in self.rooms:
            if room.contains_point(x, y):
                return True

        for corridor in self.corridors:
            if corridor.contains_point(x, y):
                return True

        return False

    def is_wall(self, x: int, y: int) -> bool:
        """
        Check if a tile is a wall: not walkable itself, but directly
        adjacent (including diagonals) to at least one walkable tile.
        """
        if self.is_walkable(x, y):
            return False

        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                if self.is_walkable(x + dx, y + dy):
                    return True

        return False

    def get_tile_symbol(self, x: int, y: int) -> str:
        """Get the display symbol for a tile at (x, y)"""
        if self.is_locked_door(x, y):
            return self.TILE_DOOR
        if self.is_walkable(x, y):
            for corridor in self.corridors:
                if corridor.contains_point(x, y):
                    return self.TILE_CORRIDOR
            return self.TILE_FLOOR

        if self.is_wall(x, y):
            return self.TILE_WALL

        return self.TILE_EMPTY

    def get_random_walkable_position(self) -> Tuple[int, int]:
        """Get a random walkable position on the level"""
        for _ in range(1000):
            x = random.randint(0, self.width  - 1)
            y = random.randint(0, self.height - 1)
            if self.is_walkable(x, y):
                return (x, y)

        if self.start_room:
            return self.start_room.get_center()

        return (0, 0)