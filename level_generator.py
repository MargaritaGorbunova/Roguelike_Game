"""Level Generator - Procedural dungeon generation"""

import random
from typing import Dict, List, Set, Tuple, Optional
from domain.entities.level import Level
from domain.entities.room import Room
from domain.entities.corridor import Corridor
from domain.entities.item import (
    Item, ItemType,
    make_food, make_elixir, make_scroll, make_weapon, make_key,
)
from domain.services.enemy_factory import EnemyFactory


class LevelGenerator:
    KEY_COLORS = ["red", "blue", "yellow"]
    """
    Procedural level generator using 3x3 grid approach.

    Generates levels with:
    - 9 rooms (one per grid section)
    - Corridors connecting all rooms via a random MST (Kruskal's algorithm)
    - Guaranteed connectivity with exactly 8 corridors (N-1 for N=9 rooms)
    - Unique topology on every run
    - Designated start and exit rooms
    - Items placed in rooms according to depth-scaled probabilities
    - Enemies placed in all non-start rooms according to depth-scaled counts

    Room layout (indices):
          [0]─[1]─[2]
           |   |   |
          [3]─[4]─[5]
           |   |   |
          [6]─[7]─[8]

    Candidate edges are all grid-adjacent pairs (horizontal and vertical).
    Kruskal's picks a random spanning tree from those 12 candidates.
    Each selected edge is then built as a stubbed L-shaped corridor.
    """

    GRID_ROWS = 3
    GRID_COLS = 3

    MIN_ROOM_SIZE = 5
    MAX_ROOM_SIZE = 12

    OUTER_PAD = 1   # gap from map border
    INNER_PAD = 2   # gap from inter-section boundary (neighbour rooms)

    def __init__(
        self,
        level_number: int,
        map_width: int = 80,
        map_height: int = 37,
        difficulty_bias: int = 0,
    ) -> None:
        self.level_number = level_number
        self.map_width    = map_width
        self.map_height   = map_height
        self.difficulty_bias = max(-2, min(2, difficulty_bias))
        self.rooms:     List[Room]     = []
        self.corridors: List[Corridor] = []
        self._corridor_links: List[Tuple[int, int, Corridor]] = []

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def generate_level(self) -> Level:
        """Generate a complete dungeon level."""
        self.rooms     = []
        self.corridors = []
        self._corridor_links = []

        section_width  = self.map_width  // self.GRID_COLS
        section_height = self.map_height // self.GRID_ROWS

        for row in range(self.GRID_ROWS):
            for col in range(self.GRID_COLS):
                section_x = col * section_width
                section_y = row * section_height
                room = self._generate_room_in_section(
                    section_x, section_y, section_width, section_height
                )
                self.rooms.append(room)

        self._connect_rooms()

        level = Level(
            level_number=self.level_number,
            width=self.map_width,
            height=self.map_height
        )

        for room in self.rooms:
            level.add_room(room)
        for corridor in self.corridors:
            level.add_corridor(corridor)

        start_room, exit_room = random.sample(self.rooms, 2)
        level.set_start_room(start_room)
        level.set_exit_room(exit_room)
        self._place_locked_doors_and_keys(level, start_room, exit_room)

        # Place items and enemies AFTER start/exit rooms are set
        self._place_items(level)
        self._place_enemies(level)

        return level

    def get_room_count(self) -> int:
        return len(self.rooms)

    def get_corridor_count(self) -> int:
        return len(self.corridors)

    # ------------------------------------------------------------------ #
    #  Enemy placement                                                     #
    # ------------------------------------------------------------------ #

    def _place_enemies(self, level: Level) -> None:
        """Разместить врагов во всех комнатах кроме стартовой."""
        factory = EnemyFactory(self.level_number, self.difficulty_bias)

        for room in level.rooms:
            if room is level.start_room:
                continue

            count = factory.enemies_per_room_count()
            for _ in range(count):
                pos = level.find_free_tile_in_room(room)
                if pos is None:
                    break
                enemy = factory.create_random(pos)
                enemy.room = room
                level.add_enemy(enemy)

    # ------------------------------------------------------------------ #
    #  Item placement                                                      #
    # ------------------------------------------------------------------ #

    # Loot table: weights for [FOOD, ELIXIR, SCROLL, WEAPON] per tier.
    # Tier is determined by level_number (1-7, 8-14, 15-21).
    _LOOT_WEIGHTS = {
        "early":  [40, 25, 20, 15],   # levels 1-7
        "mid":    [30, 25, 25, 20],   # levels 8-14
        "late":   [20, 25, 35, 20],   # levels 15-21
    }
    _LOOT_TYPES = [ItemType.FOOD, ItemType.ELIXIR, ItemType.SCROLL, ItemType.WEAPON]

    # How many items can appear in a single non-start room (min, max)
    _ITEMS_PER_ROOM = (0, 3)

    def _get_tier(self) -> str:
        if self.level_number <= 7:
            return "early"
        if self.level_number <= 14:
            return "mid"
        return "late"

    def _random_item(self) -> Item:
        """Pick a random item type using depth-scaled weights, then build it."""
        weights    = self._get_loot_weights()
        item_type, = random.choices(self._LOOT_TYPES, weights=weights, k=1)

        if item_type == ItemType.FOOD:
            return make_food(
                name="Ration",
                health_restore=random.randint(15, 30),
            )

        if item_type == ItemType.ELIXIR:
            stat  = random.choice(["health", "dexterity", "strength"])
            bonus = random.randint(3, 8)
            kwargs = {
                "max_health_bonus": bonus if stat == "health"    else 0,
                "dexterity_bonus":  bonus if stat == "dexterity" else 0,
                "strength_bonus":   bonus if stat == "strength"  else 0,
                "duration_turns":   random.randint(8, 20),
            }
            return make_elixir(name=f"Elixir of {stat.capitalize()}", **kwargs)

        if item_type == ItemType.SCROLL:
            stat  = random.choice(["health", "dexterity", "strength"])
            bonus = random.randint(2, 5)
            kwargs = {
                "max_health_bonus": bonus if stat == "health"    else 0,
                "dexterity_bonus":  bonus if stat == "dexterity" else 0,
                "strength_bonus":   bonus if stat == "strength"  else 0,
            }
            return make_scroll(name=f"Scroll of {stat.capitalize()}", **kwargs)

        # WEAPON
        tier_bonus = (self.level_number - 1) // 7   # 0 / 1 / 2
        names      = ["Dagger", "Short Sword", "Broad Sword", "War Axe", "Battle Hammer"]
        name       = random.choice(names)
        strength   = random.randint(5 + tier_bonus * 5, 10 + tier_bonus * 8)
        return make_weapon(name=name, weapon_strength=strength)

    def _place_items(self, level: Level) -> None:
        """
        Scatter items across all non-start rooms.

        Special rule for level 1:
            The start room always contains a Dagger and a Ration so the
            player is never completely unequipped at the beginning.
        """
        # --- Guaranteed starter kit on level 1 ---
        if self.level_number == 1 and level.start_room:
            starter_items = [
                make_weapon(name="Dagger", weapon_strength=5),
                make_food(name="Ration",   health_restore=20),
            ]
            for item in starter_items:
                pos = level.find_free_tile_in_room(level.start_room)
                if pos:
                    level.place_item(item, pos[0], pos[1])

        # --- Random loot in every non-start room ---
        for room in level.rooms:
            if room is level.start_room:
                continue

            count = random.randint(*self._get_items_per_room())
            for _ in range(count):
                pos = level.find_free_tile_in_room(room)
                if pos is None:
                    break   # room is completely packed (very unlikely)
                item = self._random_item()
                level.place_item(item, pos[0], pos[1])

    def _get_loot_weights(self) -> List[int]:
        weights = list(self._LOOT_WEIGHTS[self._get_tier()])
        bias = self.difficulty_bias
        if bias < 0:
            v = abs(bias)
            weights[0] += 6 * v
            weights[1] += 4 * v
            weights[2] = max(1, weights[2] - 3 * v)
            weights[3] = max(1, weights[3] - 3 * v)
        elif bias > 0:
            weights[0] = max(1, weights[0] - 4 * bias)
            weights[1] = max(1, weights[1] - 2 * bias)
            weights[2] += 3 * bias
            weights[3] += 3 * bias
        return weights

    def _get_items_per_room(self) -> Tuple[int, int]:
        lo, hi = self._ITEMS_PER_ROOM
        if self.difficulty_bias < 0:
            v = abs(self.difficulty_bias)
            hi += v
            lo = min(hi, lo + (1 if v > 1 else 0))
        elif self.difficulty_bias > 0:
            lo = max(0, lo - self.difficulty_bias)
            hi = max(lo, hi - self.difficulty_bias)
        return lo, hi

    # ------------------------------------------------------------------ #
    #  Room generation                                                     #
    # ------------------------------------------------------------------ #

    def _generate_room_in_section(
        self,
        section_x: int,
        section_y: int,
        section_width: int,
        section_height: int
    ) -> Room:
        """
        Generate a random room within a grid section.

        Padding rules:
        - OUTER_PAD (1) from the outer map edge
        - INNER_PAD (2) from every inter-section boundary
        """
        is_left_col   = (section_x == 0)
        is_top_row    = (section_y == 0)
        is_right_col  = (section_x + section_width  >= self.map_width)
        is_bottom_row = (section_y + section_height >= self.map_height)

        pad_left   = self.OUTER_PAD if is_left_col   else self.INNER_PAD
        pad_right  = self.OUTER_PAD if is_right_col  else self.INNER_PAD
        pad_top    = self.OUTER_PAD if is_top_row     else self.INNER_PAD
        pad_bottom = self.OUTER_PAD if is_bottom_row  else self.INNER_PAD

        inner_w = section_width  - pad_left - pad_right
        inner_h = section_height - pad_top  - pad_bottom

        room_width = random.randint(
            self.MIN_ROOM_SIZE,
            max(self.MIN_ROOM_SIZE, min(self.MAX_ROOM_SIZE, inner_w))
        )
        room_height = random.randint(
            self.MIN_ROOM_SIZE,
            max(self.MIN_ROOM_SIZE, min(self.MAX_ROOM_SIZE, inner_h))
        )

        x_min = section_x + pad_left
        y_min = section_y + pad_top
        x_max = section_x + section_width  - pad_right  - room_width
        y_max = section_y + section_height - pad_bottom - room_height

        room_x = random.randint(x_min, max(x_min, x_max))
        room_y = random.randint(y_min, max(y_min, y_max))

        return Room(room_x, room_y, room_width, room_height)

    # ------------------------------------------------------------------ #
    #  MST connectivity (Kruskal)                                          #
    # ------------------------------------------------------------------ #

    def _build_candidate_edges(self) -> List[Tuple[int, int, str]]:
        """
        Return all grid-adjacent room pairs as candidate edges.

        Each edge is (room_index_a, room_index_b, orientation) where
        orientation is "horizontal" (left-right neighbors) or
        "vertical" (top-bottom neighbors).

        For a 3×3 grid this produces 12 candidates:
            6 horizontal  (pairs in the same row)
            6 vertical    (pairs in the same column)
        """
        edges = []
        for row in range(self.GRID_ROWS):
            for col in range(self.GRID_COLS):
                idx = row * self.GRID_COLS + col

                # right neighbor
                if col + 1 < self.GRID_COLS:
                    edges.append((idx, idx + 1, "horizontal"))

                # bottom neighbor
                if row + 1 < self.GRID_ROWS:
                    edges.append((idx, idx + self.GRID_COLS, "vertical"))

        return edges

    # Probability of adding any bonus edges at all
    EXTRA_EDGE_CHANCE = 0.20
    # Maximum number of bonus edges when they do appear
    EXTRA_EDGE_MAX = 3

    def _connect_rooms(self) -> None:
        """
        Connect all rooms using a random spanning tree (Kruskal's algorithm),
        then optionally add a few extra edges for loops.

        Steps:
        1. Build the list of all 12 candidate edges (grid adjacencies).
        2. Shuffle them (equivalent to random Kruskal weights).
        3. Union-Find picks exactly N-1 = 8 edges → spanning tree.
        4. With probability EXTRA_EDGE_CHANCE, pick 1–EXTRA_EDGE_MAX
           edges from the remaining candidates and add them as bonus
           corridors, creating loops in the dungeon layout.
        5. Build a stubbed L-shaped corridor for every selected edge.
        """
        n = len(self.rooms)  # 9

        # --- Union-Find helpers ---
        parent = list(range(n))

        def find(v: int) -> int:
            while parent[v] != v:
                parent[v] = parent[parent[v]]  # path compression
                v = parent[v]
            return v

        def union(a: int, b: int) -> bool:
            """Merge sets. Returns True if they were different sets."""
            ra, rb = find(a), find(b)
            if ra == rb:
                return False
            parent[ra] = rb
            return True

        # --- Kruskal: shuffle edges, pick spanning tree ---
        candidates = self._build_candidate_edges()
        random.shuffle(candidates)

        mst_edges:      List[Tuple[int, int, str]] = []
        leftover_edges: List[Tuple[int, int, str]] = []

        for edge in candidates:
            a, b, orientation = edge
            if union(a, b):
                mst_edges.append(edge)
            else:
                leftover_edges.append(edge)
            if len(mst_edges) == n - 1:
                break

        evaluated = len(mst_edges) + len(leftover_edges)
        leftover_edges.extend(candidates[evaluated:])

        # --- Optional bonus edges (loops) ---
        extra_edges: List[Tuple[int, int, str]] = []
        if leftover_edges and random.random() < self.EXTRA_EDGE_CHANCE:
            count = random.randint(1, min(self.EXTRA_EDGE_MAX, len(leftover_edges)))
            extra_edges = random.sample(leftover_edges, count)

        # --- Build corridors for every selected edge ---
        for a, b, orientation in mst_edges + extra_edges:
            corridor = self._build_corridor_between(
                self.rooms[a], self.rooms[b], orientation
            )
            self.corridors.append(corridor)
            self._corridor_links.append((a, b, corridor))

    def _place_locked_doors_and_keys(
        self,
        level: Level,
        start_room: Room,
        exit_room: Room,
    ) -> None:
        if len(self._corridor_links) < 2:
            return
        max_locks = 0
        if self.level_number >= 3:
            max_locks = 1
        if self.level_number >= 8:
            max_locks = 2
        if self.level_number >= 15:
            max_locks = 3
        if max_locks == 0:
            return
        lock_count = random.randint(1, min(max_locks, len(self._corridor_links)))
        start_idx = self.rooms.index(start_room)
        exit_idx = self.rooms.index(exit_room)
        for _ in range(50):
            selected = random.sample(self._corridor_links, lock_count)
            colors = self.KEY_COLORS[:lock_count]
            random.shuffle(colors)
            door_by_edge: Dict[Tuple[int, int], str] = {}
            for idx, link in enumerate(selected):
                a, b, _ = link
                key = (min(a, b), max(a, b))
                door_by_edge[key] = colors[idx]
            key_room_by_color: Dict[str, int] = {}
            owned: Set[str] = set()
            valid = True
            for color in colors:
                reachable = self._reachable_rooms(start_idx, owned, door_by_edge)
                candidates = [r for r in reachable if r != start_idx]
                if not candidates:
                    valid = False
                    break
                key_room_by_color[color] = random.choice(candidates)
                owned.add(color)
            if not valid:
                continue
            reachable_end = self._reachable_rooms(start_idx, set(colors), door_by_edge)
            if exit_idx not in reachable_end:
                continue
            occupied: Set[Tuple[int, int]] = set(level.items.keys())
            key_positions: Dict[str, Tuple[int, int]] = {}
            for color in colors:
                room = level.rooms[key_room_by_color[color]]
                pos = self._pick_free_tile_in_room(level, room, occupied)
                if pos is None:
                    valid = False
                    break
                key_positions[color] = pos
                occupied.add(pos)
            if not valid:
                continue
            for a, b, corridor in selected:
                key = (min(a, b), max(a, b))
                color = door_by_edge[key]
                dx, dy = corridor.start
                level.add_locked_door(dx, dy, color)
            for color, (kx, ky) in key_positions.items():
                key_item = make_key(name=f"{color.capitalize()} key", key_color=color)
                level.place_item(key_item, kx, ky)
            return

    def _reachable_rooms(
        self,
        start_room_idx: int,
        owned_keys: Set[str],
        door_by_edge: Dict[Tuple[int, int], str],
    ) -> Set[int]:
        queue: List[int] = [start_room_idx]
        visited: Set[int] = {start_room_idx}
        while queue:
            current = queue.pop(0)
            for a, b, _ in self._corridor_links:
                nxt = None
                if a == current:
                    nxt = b
                elif b == current:
                    nxt = a
                if nxt is None:
                    continue
                edge = (min(a, b), max(a, b))
                color = door_by_edge.get(edge)
                if color is not None and color not in owned_keys:
                    continue
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)
        return visited

    def _pick_free_tile_in_room(
        self,
        level: Level,
        room: Room,
        occupied: Set[Tuple[int, int]],
    ) -> Optional[Tuple[int, int]]:
        for _ in range(200):
            x = random.randint(room.x, room.x + room.width - 1)
            y = random.randint(room.y, room.y + room.height - 1)
            if (x, y) in occupied:
                continue
            if level.exit_pos and (x, y) == level.exit_pos:
                continue
            return (x, y)
        return None

    def _build_corridor_between(
        self,
        room_a: Room,
        room_b: Room,
        orientation: str
    ) -> Corridor:
        """
        Build a stubbed L-shaped corridor between two adjacent rooms.

        orientation "horizontal": room_a is to the left of room_b.
            room_a's right wall  →  room_b's left wall
        orientation "vertical":   room_a is above room_b.
            room_a's bottom wall →  room_b's top wall
        """
        if orientation == "horizontal":
            wx1, wy1 = room_a.get_wall_point("right")
            wx2, wy2 = room_b.get_wall_point("left")
            stub_a = (wx1 + 1, wy1)
            stub_b = (wx2 - 1, wy2)
        else:  # vertical
            wx1, wy1 = room_a.get_wall_point("bottom")
            wx2, wy2 = room_b.get_wall_point("top")
            stub_a = (wx1, wy1 + 1)
            stub_b = (wx2, wy2 - 1)

        return self._create_stubbed_corridor(
            wall_a=(wx1, wy1),
            stub_a=stub_a,
            stub_b=stub_b,
            wall_b=(wx2, wy2),
            orientation=orientation
        )

    # ------------------------------------------------------------------ #
    #  Corridor path builder                                               #
    # ------------------------------------------------------------------ #

    def _create_stubbed_corridor(
        self,
        wall_a: Tuple[int, int],
        stub_a: Tuple[int, int],
        stub_b: Tuple[int, int],
        wall_b: Tuple[int, int],
        orientation: str = "horizontal"
    ) -> Corridor:
        """
        Create a corridor with stubs at both ends and an L-shaped middle.

        Structure:
            wall_a → stub_a → (L-path) → stub_b → wall_b

        orientation "horizontal": horizontal segment first, then vertical.
        orientation "vertical":   vertical segment first, then horizontal.
        """
        path: List[Tuple[int, int]] = []

        path.append(wall_a)
        path.append(stub_a)

        x1, y1 = stub_a
        x2, y2 = stub_b

        if orientation == "horizontal":
            x_step = 1 if x2 > x1 else -1
            for x in range(x1, x2 + x_step, x_step):
                path.append((x, y1))

            y_step = 1 if y2 > y1 else -1
            for y in range(y1, y2 + y_step, y_step):
                path.append((x2, y))
        else:
            y_step = 1 if y2 > y1 else -1
            for y in range(y1, y2 + y_step, y_step):
                path.append((x1, y))

            x_step = 1 if x2 > x1 else -1
            for x in range(x1, x2 + x_step, x_step):
                path.append((x, y2))

        path.append(stub_b)
        path.append(wall_b)

        # Deduplicate while preserving order
        seen: set = set()
        clean_path: List[Tuple[int, int]] = []
        for point in path:
            if point not in seen:
                seen.add(point)
                clean_path.append(point)

        return Corridor(start=wall_a, end=wall_b, path=clean_path)