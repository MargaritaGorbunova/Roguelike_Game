"""Game Renderer - Curses-based presentation layer"""

import curses
from collections import deque
from typing import Any, List, Optional
from domain.entities.level import Level
from domain.entities.player import Player
from domain.entities.game_session import GameSession
from domain.entities.run_stats import RunStats
from domain.entities.item import Item, ItemType


class GameRenderer:
    """
    Handles all curses rendering for the game.

    This is the View layer in MVC architecture.
    Depends on domain entities but domain does not depend on this.
    """

    # Map tile symbols
    TILE_WALL     = "#"
    TILE_FLOOR    = "."
    TILE_CORRIDOR = "+"
    TILE_PLAYER   = "@"
    TILE_EXIT     = "▼"
    TILE_EMPTY    = "░"

    # Color pair ids
    COLOR_WALL         = 1
    COLOR_FLOOR        = 2
    COLOR_PLAYER       = 3
    COLOR_EXIT         = 4
    COLOR_CORRIDOR     = 5
    COLOR_UI           = 6
    COLOR_EMPTY        = 7
    COLOR_ITEM_FOOD    = 8
    COLOR_ITEM_WEAPON  = 9
    COLOR_ITEM_ELIXIR  = 10
    COLOR_ITEM_SCROLL  = 11
    COLOR_ITEM_KEY_RED = 18
    COLOR_ITEM_KEY_BLUE = 19
    COLOR_ITEM_KEY_YELLOW = 20
    COLOR_MENU         = 12
    COLOR_ENEMY_GREEN  = 13
    COLOR_ENEMY_RED    = 14
    COLOR_ENEMY_WHITE  = 15
    COLOR_ENEMY_YELLOW = 16
    COLOR_WALL_DIM     = 17   # стены исследованных, но пустых комнат

    # Причины завершения забега — определяют заголовок экрана итогов
    REASON_VICTORY = "victory"
    REASON_DIED    = "died"
    REASON_QUIT    = "quit"

    # Item type → color pair
    _ITEM_COLORS = {
        ItemType.FOOD:     COLOR_ITEM_FOOD,
        ItemType.WEAPON:   COLOR_ITEM_WEAPON,
        ItemType.ELIXIR:   COLOR_ITEM_ELIXIR,
        ItemType.SCROLL:   COLOR_ITEM_SCROLL,
        ItemType.TREASURE: COLOR_EXIT,
        ItemType.KEY:      COLOR_ENEMY_WHITE,
    }

    # enemy color_name → color pair id
    _ENEMY_COLOR_MAP = {
        "green":  COLOR_ENEMY_GREEN,
        "red":    COLOR_ENEMY_RED,
        "white":  COLOR_ENEMY_WHITE,
        "yellow": COLOR_ENEMY_YELLOW,
    }

    # Context-sensitive hint lines
    _HINT_DEFAULT = (
        " WASD: Движение | H: Оружие | J: Еда | K: Эликсир | E: Свиток"
        " | T: Статистика | Tab: 2D/3D | F: Туман | Q: Меню"
    )
    _HINT_ON_EXIT = (
        " WASD: Движение | Enter: Спуститься на следующий уровень"
        " | T: Статистика | Tab: 2D/3D | F: Туман | Q: Меню"
    )

    def __init__(self, screen: Any) -> None:
        self.screen = screen
        self.screen_height, self.screen_width = screen.getmaxyx()

        self.map_display_height = self.screen_height - 5
        self.map_display_width  = self.screen_width

        self.camera_x = 0
        self.camera_y = 0

        self._on_exit = False
        self._message_log: deque = deque(maxlen=3)

        self._setup_colors()

    def _setup_colors(self) -> None:
        """Initialize color pairs for rendering"""
        curses.start_color()
        curses.use_default_colors()

        curses.init_pair(self.COLOR_WALL,         curses.COLOR_WHITE,   -1)
        curses.init_pair(self.COLOR_FLOOR,        curses.COLOR_BLACK,   -1)
        curses.init_pair(self.COLOR_PLAYER,       curses.COLOR_GREEN,   -1)
        curses.init_pair(self.COLOR_EXIT,         curses.COLOR_MAGENTA, -1)
        curses.init_pair(self.COLOR_CORRIDOR,     curses.COLOR_CYAN,    -1)
        curses.init_pair(self.COLOR_UI,           curses.COLOR_CYAN,    -1)
        curses.init_pair(self.COLOR_EMPTY,        curses.COLOR_BLACK,   -1)
        curses.init_pair(self.COLOR_ITEM_FOOD,    curses.COLOR_GREEN,   -1)
        curses.init_pair(self.COLOR_ITEM_WEAPON,  curses.COLOR_WHITE,   -1)
        curses.init_pair(self.COLOR_ITEM_ELIXIR,  curses.COLOR_BLUE,    -1)
        curses.init_pair(self.COLOR_ITEM_SCROLL,  curses.COLOR_YELLOW,  -1)
        curses.init_pair(self.COLOR_ITEM_KEY_RED, curses.COLOR_RED,     -1)
        curses.init_pair(self.COLOR_ITEM_KEY_BLUE, curses.COLOR_BLUE,   -1)
        curses.init_pair(self.COLOR_ITEM_KEY_YELLOW, curses.COLOR_YELLOW, -1)
        curses.init_pair(self.COLOR_MENU,         curses.COLOR_BLACK,   curses.COLOR_CYAN)
        curses.init_pair(self.COLOR_ENEMY_GREEN,  curses.COLOR_GREEN,   -1)
        curses.init_pair(self.COLOR_ENEMY_RED,    curses.COLOR_RED,     -1)
        curses.init_pair(self.COLOR_ENEMY_WHITE,  curses.COLOR_WHITE,   -1)
        curses.init_pair(self.COLOR_ENEMY_YELLOW, curses.COLOR_YELLOW,  -1)
        # Приглушённые стены для исследованных, но пустых комнат
        curses.init_pair(self.COLOR_WALL_DIM,     curses.COLOR_WHITE,   -1)

    # ------------------------------------------------------------------ #
    #  Main render                                                         #
    # ------------------------------------------------------------------ #

    def render(self, game_session: GameSession) -> None:
        """Render the complete game state."""
        self.screen.clear()

        level  = game_session.get_current_level()
        player = game_session.get_player()

        self._on_exit = bool(
            level.exit_pos and level.exit_pos == player.get_position()
        )

        # Вычисляем один раз — используем в нескольких методах
        px, py = player.get_position()
        player_room = level.get_player_room(px, py)

        self._render_map(level, player_room, px, py)
        self._render_exit(level, player_room, px, py)
        self._render_items(level, player_room, px, py)
        self._render_enemies(level, player_room, px, py)
        self._render_player(player)
        self._render_status(game_session)
        self._render_inventory(game_session)
        self._render_hints()
        self._render_messages()

        self.screen.refresh()

    # ------------------------------------------------------------------ #
    #  Map                                                                 #
    # ------------------------------------------------------------------ #

    def _render_map(self, level, player_room, px, py):
        doorways = set()
        for corridor in level.corridors:
            doorways.add(corridor.start)
            doorways.add(corridor.end)

        for y in range(self.map_display_height):
            for x in range(self.map_display_width):
                map_x = x + self.camera_x
                map_y = y + self.camera_y

                if not (0 <= map_x < level.width):
                    continue
                if not (0 <= map_y < level.height):
                    continue

                if level.fog_enabled:
                    if not level.is_tile_visible(map_x, map_y, player_room):
                        continue

                    # Тайл в зоне текущей комнаты (с запасом на стены)?
                    in_current_zone = (
                        player_room is not None and
                        player_room.x - 1 <= map_x <= player_room.x + player_room.width and
                        player_room.y - 1 <= map_y <= player_room.y + player_room.height
                    )
                    in_visible_corridor = (map_x, map_y) in level.currently_visible

                    symbol = level.get_tile_symbol(map_x, map_y)

                    if not in_current_zone and not in_visible_corridor:
                        # Исследованная пустая комната — только стены приглушённо
                        if symbol == Level.TILE_WALL:
                            try:
                                self.screen.addch(
                                    y, x, symbol,
                                    curses.color_pair(self.COLOR_WALL_DIM) | curses.A_DIM
                                )
                            except curses.error:
                                pass
                        continue
                else:
                    symbol = level.get_tile_symbol(map_x, map_y)

                if (map_x, map_y) in doorways and symbol == self.TILE_CORRIDOR:
                    color = curses.color_pair(self.COLOR_EXIT) | curses.A_BOLD
                else:
                    color = self._get_tile_color(symbol)

                try:
                    self.screen.addch(y, x, symbol, color)
                except curses.error:
                    pass

    # ------------------------------------------------------------------ #
    #  Items on floor                                                      #
    # ------------------------------------------------------------------ #

    def _render_items(
        self,
        level: Level,
        player_room,
        px: int,
        py: int,
    ) -> None:
        """Рисует предметы только в видимых зонах."""
        for (map_x, map_y), item in level.get_all_items().items():
            # Предметы видны только в текущей комнате игрока
            if level.fog_enabled:
                in_current_room = (
                    player_room is not None
                    and player_room.contains_point(map_x, map_y)
                )
                in_visible_corridor = (map_x, map_y) in level.currently_visible
                if not in_current_room and not in_visible_corridor:
                    continue

            screen_x = map_x - self.camera_x
            screen_y = map_y - self.camera_y

            if not (0 <= screen_x < self.map_display_width):
                continue
            if not (0 <= screen_y < self.map_display_height):
                continue

            color_id = self._ITEM_COLORS.get(item.item_type, self.COLOR_FLOOR)
            if item.item_type == ItemType.KEY:
                color_id = self._get_key_color_id(item.key_color)
            try:
                self.screen.addstr(
                    screen_y, screen_x,
                    item.symbol,
                    curses.color_pair(color_id) | curses.A_BOLD
                )
            except curses.error:
                pass

    # ------------------------------------------------------------------ #
    #  Enemies                                                             #
    # ------------------------------------------------------------------ #

    def _render_enemies(
        self,
        level: Level,
        player_room,
        px: int,
        py: int,
    ) -> None:
        """Рисует врагов только в текущей комнате / зоне видимости."""
        for enemy in level.get_all_enemies():
            if not enemy.is_visible:
                continue

            ex, ey = enemy.get_position()

            # Враги видны только в текущей комнате игрока или рядом в коридоре
            if level.fog_enabled:
                in_current_room = (
                    player_room is not None
                    and player_room.contains_point(ex, ey)
                )
                in_visible_corridor = (ex, ey) in level.currently_visible
                if not in_current_room and not in_visible_corridor:
                    continue

            screen_x = ex - self.camera_x
            screen_y = ey - self.camera_y

            if not (0 <= screen_x < self.map_display_width):
                continue
            if not (0 <= screen_y < self.map_display_height):
                continue

            color_id = self._ENEMY_COLOR_MAP.get(enemy.color_name, self.COLOR_ENEMY_WHITE)
            try:
                self.screen.addstr(
                    screen_y, screen_x,
                    enemy.symbol,
                    curses.color_pair(color_id) | curses.A_BOLD
                )
            except curses.error:
                pass

    # ------------------------------------------------------------------ #
    #  Player                                                              #
    # ------------------------------------------------------------------ #

    def _render_player(self, player: Player) -> None:
        px, py   = player.get_position()
        screen_x = px - self.camera_x
        screen_y = py - self.camera_y

        if 0 <= screen_x < self.map_display_width:
            if 0 <= screen_y < self.map_display_height:
                try:
                    self.screen.addstr(
                        screen_y, screen_x,
                        self.TILE_PLAYER,
                        curses.color_pair(self.COLOR_PLAYER) | curses.A_BOLD
                    )
                except curses.error:
                    pass

    # ------------------------------------------------------------------ #
    #  Exit portal                                                         #
    # ------------------------------------------------------------------ #

    def _render_exit(
        self,
        level: Level,
        player_room,
        px: int,
        py: int,
    ) -> None:
        """Рисует выход только если он в видимой зоне."""
        if not level.exit_pos:
            return

        exit_x, exit_y = level.exit_pos

        # Выход виден только если его комната исследована
        if level.fog_enabled:
            exit_visible = not level.fog_enabled or level.is_tile_visible(
                exit_x, exit_y, player_room
            )
            if not exit_visible:
                return

        screen_x = exit_x - self.camera_x
        screen_y = exit_y - self.camera_y

        if 0 <= screen_x < self.map_display_width:
            if 0 <= screen_y < self.map_display_height:
                try:
                    self.screen.addstr(
                        screen_y, screen_x,
                        self.TILE_EXIT,
                        curses.color_pair(self.COLOR_EXIT) | curses.A_BOLD
                    )
                except curses.error:
                    pass

    # ------------------------------------------------------------------ #
    #  UI rows                                                             #
    # ------------------------------------------------------------------ #

    def _render_status(self, game_session: GameSession) -> None:
        """Row -2: character stats + индикатор тумана."""
        player    = game_session.get_player()
        level     = game_session.get_current_level()
        level_num = game_session.get_level_number()
        treasure  = player.backpack.get_treasure_value()

        fog_indicator = "" if level.fog_enabled else " [ТУМАН ВЫКЛ]"

        text = (
            f" Уровень: {level_num}/21 |"
            f" HP: {player.get_health()}/{player.get_max_health()} |"
            f" СИЛ: {player.get_effective_strength()} |"
            f" ЛОВ: {player.get_dexterity()} |"
            f" Золото: {treasure}"
            f"{fog_indicator}"
        )

        try:
            self.screen.addstr(
                self.screen_height - 2, 0,
                text,
                curses.color_pair(self.COLOR_UI) | curses.A_REVERSE
            )
        except curses.error:
            pass

    def _render_inventory(self, game_session: GameSession) -> None:
        """Row -3: backpack contents and equipped weapon."""
        player = game_session.get_player()
        bp     = player.backpack

        weapon   = player.get_equipped_weapon()
        weapon_s = weapon_s = f"{weapon.name} [сила: {weapon.weapon_strength}]" if weapon else "Без оружия"

        food_count   = bp.count(ItemType.FOOD)
        elixir_count = bp.count(ItemType.ELIXIR)
        scroll_count = bp.count(ItemType.SCROLL)
        weapon_count = bp.count(ItemType.WEAPON)
        keys = sorted(player.keys)
        keys_text = ", ".join(keys) if keys else "нет"

        text = (
            f" Рюкзак:"
            f"  % Еда:{food_count}"
            f"  ! Эликсир:{elixir_count}"
            f"  ? Свиток:{scroll_count}"
            f"  / Оружие:{weapon_count}"
            f"  k Ключи:{keys_text}"
            f"  | Экипировано: {weapon_s}"
        )

        try:
            self.screen.addstr(
                self.screen_height - 3, 0,
                text,
                curses.color_pair(self.COLOR_UI) | curses.A_REVERSE
            )
        except curses.error:
            pass

    def _render_hints(self) -> None:
        """Row -1: context-sensitive control hints."""
        hint = self._HINT_ON_EXIT if self._on_exit else self._HINT_DEFAULT
        try:
            self.screen.addstr(
                self.screen_height - 1, 0,
                hint,
                curses.color_pair(self.COLOR_UI)
            )
        except curses.error:
            pass

    # ------------------------------------------------------------------ #
    #  Message log                                                         #
    # ------------------------------------------------------------------ #

    def show_message(self, message: str) -> None:
        """Push a message into the rolling log (displayed on next render)."""
        self._message_log.append(message)

    def _render_messages(self) -> None:
        """Rows -6/-5/-4: rolling message log (3 lines)."""
        base_row = self.screen_height - 6
        log = list(self._message_log)

        while len(log) < 3:
            log.insert(0, "")

        for i, msg in enumerate(log):
            is_latest = (i == 2) and bool(msg)
            prefix = "> " if msg else "  "
            text = (prefix + msg)[:self.screen_width - 1].ljust(self.screen_width - 1)

            if is_latest:
                attr = curses.color_pair(self.COLOR_UI) | curses.A_BOLD
            else:
                attr = curses.A_NORMAL

            try:
                self.screen.addstr(base_row + i, 0, text, attr)
            except curses.error:
                pass

    # ------------------------------------------------------------------ #
    #  Item selection menu                                                 #
    # ------------------------------------------------------------------ #

    def show_item_menu(
        self,
        title: str,
        items: List[Item],
        show_unequip: bool = False,
    ) -> None:
        """Draw an item-selection overlay on top of the map."""
        lines: List[str] = [f" {title} ", ""]

        if show_unequip:
            lines.append("  0 — Снять оружие")

        if items:
            for i, item in enumerate(items, start=1):
                if item.item_type == ItemType.WEAPON:
                    lines.append(f"  {i} — {item.name}  [сила: {item.weapon_strength}]")
                else:
                    lines.append(f"  {i} — {item.name}")
        else:
            lines.append("  (пусто)")

        lines.append("")
        lines.append("  Esc — отмена")

        self._draw_popup(lines)

    # ------------------------------------------------------------------ #
    #  Stats popup (Tab)                                                   #
    # ------------------------------------------------------------------ #

    def show_stats_popup(self, game_session: GameSession) -> None:
        """Draw a popup with current run statistics over the game map."""
        stats     = game_session.get_stats()
        player    = game_session.get_player()
        level_num = game_session.get_level_number()
        treasure  = player.backpack.get_treasure_value()

        lines = [
            f" Статистика забега — {stats.nickname} ",
            "",
            f"  Уровень:          {level_num} / 21",
            f"  Золото:           {treasure}",
            f"  Убито врагов:     {stats.enemies_killed}",
            f"  Еды съедено:      {stats.food_eaten}",
            f"  Эликсиров выпито: {stats.elixirs_used}",
            f"  Свитков прочтено: {stats.scrolls_read}",
            f"  Атак совершено:   {stats.attacks_made}",
            f"  Получено ударов:  {stats.hits_taken}",
            f"  Время:            {stats.format_current_duration()}",
            "",
            "  Esc — закрыть",
        ]

        self._draw_popup(lines)

    # ------------------------------------------------------------------ #
    #  Quit menu (Q)                                                       #
    # ------------------------------------------------------------------ #

    def show_quit_menu(self) -> int:
        """
        Draw the in-game quit menu and return the selected option index.

        0 — Сохранить игру             (заглушка)
        1 — Сохранить и выйти в меню   (заглушка)
        2 — Выйти в меню
        3 — Выйти из игры
        4 — Отмена  /  Esc
        """
        options = [
            "  1. Сохранить игру                              ",
            "  2. Сохранить и выйти в меню                    ",
            "  3. Выйти в меню                                ",
            "  4. Выйти из игры                               ",
            "  5. Отмена                                      ",
        ]
        selected = 0

        self.screen.nodelay(False)
        self.screen.timeout(-1)

        while True:
            lines: List[str] = [" Пауза ", ""]
            for option in options:
                lines.append(option)
            lines.append("")
            lines.append("  W/S или ↑↓ — навигация  |  Enter — выбрать  |  Esc — отмена")

            width  = max(len(l) for l in lines) + 4
            height = len(lines) + 2
            start_y = max(0, (self.screen_height - height) // 2)
            start_x = max(0, (self.screen_width  - width)  // 2)

            for row, line in enumerate(lines):
                option_index = row - 2
                is_selected  = (0 <= option_index < len(options)
                                and option_index == selected)

                padded = ("  " + line).ljust(width)
                attr = (
                    curses.color_pair(self.COLOR_EXIT) | curses.A_BOLD | curses.A_REVERSE
                    if is_selected
                    else curses.color_pair(self.COLOR_MENU)
                )
                try:
                    self.screen.addstr(start_y + row, start_x, padded, attr)
                except curses.error:
                    pass

            self.screen.refresh()

            try:
                key = self.screen.get_wch()
            except curses.error:
                continue

            if key in ('w', 'W', 'ц', 'Ц', curses.KEY_UP):
                selected = (selected - 1) % len(options)
            elif key in ('s', 'S', 'ы', 'Ы', curses.KEY_DOWN):
                selected = (selected + 1) % len(options)
            elif key in ('\n', '\r', curses.KEY_ENTER):
                break
            elif key in (27, '\x1b'):
                selected = 4
                break

        self.screen.nodelay(True)
        self.screen.timeout(100)

        return selected

    # ------------------------------------------------------------------ #
    #  Main menu                                                           #
    # ------------------------------------------------------------------ #

    def show_main_menu(self, show_continue: bool = False) -> int:
        """
        Draw the main menu and return the index of the selected option.

        Without saved game (show_continue=False):
            0 — Новая игра
            1 — Таблица рекордов
            2 — Выход

        With saved game (show_continue=True):
            0 — Продолжить игру
            1 — Новая игра
            2 — Таблица рекордов
            3 — Выход
        """
        if show_continue:
            options = [
                "  Продолжить игру  ",
                "  Новая игра       ",
                "  Таблица рекордов ",
                "  Выход            ",
            ]
        else:
            options = ["  Новая игра  ", "  Таблица рекордов  ", "  Выход  "]
        selected = 0

        self.screen.nodelay(False)
        self.screen.timeout(-1)

        while True:
            self.screen.clear()
            h, w = self.screen.getmaxyx()

            title    = "=== R O G U E ==="
            subtitle = "Подземелье ждёт тебя"

            try:
                self.screen.addstr(
                    h // 2 - 5,
                    (w - len(title)) // 2,
                    title,
                    curses.color_pair(self.COLOR_EXIT) | curses.A_BOLD,
                )
                self.screen.addstr(
                    h // 2 - 4,
                    (w - len(subtitle)) // 2,
                    subtitle,
                    curses.color_pair(self.COLOR_UI),
                )
            except curses.error:
                pass

            for i, option in enumerate(options):
                row  = h // 2 - 1 + i * 2
                col  = (w - len(option)) // 2
                attr = (
                    curses.color_pair(self.COLOR_MENU) | curses.A_BOLD
                    if i == selected
                    else curses.color_pair(self.COLOR_UI)
                )
                try:
                    self.screen.addstr(row, col, option, attr)
                except curses.error:
                    pass

            self.screen.refresh()

            try:
                key = self.screen.get_wch()
            except curses.error:
                continue

            if key in ('w', 'W', 'ц', 'Ц', curses.KEY_UP):
                selected = (selected - 1) % len(options)
            elif key in ('s', 'S', 'ы', 'Ы', curses.KEY_DOWN):
                selected = (selected + 1) % len(options)
            elif key in ('\n', '\r', curses.KEY_ENTER):
                break

        self.screen.nodelay(True)
        self.screen.timeout(100)

        return selected

    # ------------------------------------------------------------------ #
    #  Leaderboard screen                                                  #
    # ------------------------------------------------------------------ #

    def show_leaderboard(self, records: List[RunStats]) -> None:
        """Draw the leaderboard screen. Blocks until any key is pressed."""
        self.screen.nodelay(False)
        self.screen.timeout(-1)
        self.screen.clear()

        h, w = self.screen.getmaxyx()

        title = "=== ТАБЛИЦА РЕКОРДОВ ==="
        try:
            self.screen.addstr(
                2, (w - len(title)) // 2,
                title,
                curses.color_pair(self.COLOR_EXIT) | curses.A_BOLD,
            )
        except curses.error:
            pass

        header = (
            f"  {'#':<3} {'Игрок':<16} {'Золото':>7} "
            f"{'Уровень':>8} {'Убийств':>8} {'Время':>7}  "
        )
        try:
            self.screen.addstr(
                4, (w - len(header)) // 2,
                header,
                curses.color_pair(self.COLOR_UI) | curses.A_BOLD | curses.A_REVERSE,
            )
        except curses.error:
            pass

        if not records:
            msg = "Рекордов пока нет. Сыграй первой!"
            try:
                self.screen.addstr(
                    6, (w - len(msg)) // 2,
                    msg,
                    curses.color_pair(self.COLOR_UI),
                )
            except curses.error:
                pass
        else:
            for i, run in enumerate(records):
                row = 5 + i + 1
                if row >= h - 2:
                    break

                victory_mark = "★" if run.victory else " "
                line = (
                    f"  {victory_mark}{i + 1:<3}"
                    f" {run.nickname:<16}"
                    f" {run.treasure:>7}"
                    f" {run.level_reached:>5}/21"
                    f" {run.enemies_killed:>8}"
                    f" {run.format_duration():>7}  "
                )
                attr = (
                    curses.color_pair(self.COLOR_EXIT) | curses.A_BOLD
                    if run.victory
                    else curses.A_NORMAL
                )
                try:
                    self.screen.addstr(row, (w - len(line)) // 2, line, attr)
                except curses.error:
                    pass

        footer = "Любая клавиша — вернуться в меню"
        try:
            self.screen.addstr(
                h - 2, (w - len(footer)) // 2,
                footer,
                curses.color_pair(self.COLOR_UI),
            )
        except curses.error:
            pass

        self.screen.refresh()
        try:
            self.screen.get_wch()
        except curses.error:
            pass

        self.screen.nodelay(True)
        self.screen.timeout(100)

    # ------------------------------------------------------------------ #
    #  Game over / victory screen                                          #
    # ------------------------------------------------------------------ #

    def show_game_over(self, game_session: GameSession, reason: str = REASON_DIED) -> None:
        """Draw the end-of-run screen with final statistics."""
        self.screen.nodelay(False)
        self.screen.timeout(-1)
        self.screen.clear()

        player    = game_session.get_player()
        stats     = game_session.get_stats()
        level_num = game_session.get_level_number()
        treasure  = player.backpack.get_treasure_value()

        h, w = self.screen.getmaxyx()

        if reason == self.REASON_VICTORY:
            title = "=== ПОБЕДА! ==="
            color = curses.color_pair(self.COLOR_EXIT) | curses.A_BOLD
        elif reason == self.REASON_DIED:
            title = "=== ВЫ ПОГИБЛИ ==="
            color = curses.color_pair(self.COLOR_UI) | curses.A_BOLD
        else:
            title = "=== GAME OVER ==="
            color = curses.color_pair(self.COLOR_UI) | curses.A_BOLD

        lines = [
            title,
            "",
            f"  Игрок:            {stats.nickname}",
            f"  Уровень:          {level_num} / 21",
            f"  Золото:           {treasure}",
            f"  Убито врагов:     {stats.enemies_killed}",
            f"  Еды съедено:      {stats.food_eaten}",
            f"  Эликсиров выпито: {stats.elixirs_used}",
            f"  Свитков прочтено: {stats.scrolls_read}",
            f"  Атак совершено:   {stats.attacks_made}",
            f"  Получено ударов:  {stats.hits_taken}",
            f"  Время:            {stats.format_duration()}",
            "",
            "  Любая клавиша — продолжить",
        ]

        start_row = max(0, h // 2 - len(lines) // 2)

        for i, line in enumerate(lines):
            row  = start_row + i
            col  = max(0, (w - len(line)) // 2)
            attr = color if i == 0 else curses.A_NORMAL
            try:
                self.screen.addstr(row, col, line, attr)
            except curses.error:
                pass

        self.screen.refresh()
        try:
            self.screen.get_wch()
        except curses.error:
            pass

        self.screen.nodelay(True)
        self.screen.timeout(100)

    # ------------------------------------------------------------------ #
    #  Camera                                                              #
    # ------------------------------------------------------------------ #

    def update_camera(
        self,
        player_x: int,
        player_y: int,
        map_width: int,
        map_height: int,
    ) -> None:
        self.camera_x = max(0, player_x - self.map_display_width  // 2)
        self.camera_y = max(0, player_y - self.map_display_height // 2)
        self.camera_x = min(self.camera_x, max(0, map_width  - self.map_display_width))
        self.camera_y = min(self.camera_y, max(0, map_height - self.map_display_height))

    # ------------------------------------------------------------------ #
    #  Internal popup helper                                               #
    # ------------------------------------------------------------------ #

    def _draw_popup(self, lines: List[str]) -> None:
        """Draw a centred popup box with the given text lines."""
        width  = max(len(l) for l in lines) + 4
        height = len(lines) + 2

        start_y = max(0, (self.screen_height - height) // 2)
        start_x = max(0, (self.screen_width  - width)  // 2)

        color = curses.color_pair(self.COLOR_MENU)

        for row, line in enumerate(lines):
            padded = ("  " + line).ljust(width)
            try:
                self.screen.addstr(start_y + row, start_x, padded, color)
            except curses.error:
                pass

        self.screen.refresh()

    # ------------------------------------------------------------------ #
    #  Helpers                                                             #
    # ------------------------------------------------------------------ #

    def _get_tile_color(self, symbol: str) -> Any:
        if symbol == Level.TILE_WALL:
            return curses.color_pair(self.COLOR_WALL)
        if symbol == Level.TILE_DOOR:
            return curses.color_pair(self.COLOR_EXIT) | curses.A_BOLD
        if symbol == Level.TILE_FLOOR:
            return curses.color_pair(self.COLOR_FLOOR)
        if symbol == Level.TILE_CORRIDOR:
            return curses.color_pair(self.COLOR_CORRIDOR)
        if symbol == Level.TILE_EMPTY:
            return curses.color_pair(self.COLOR_EMPTY) | curses.A_DIM
        return curses.color_pair(self.COLOR_FLOOR)

    def _get_key_color_id(self, key_color: str) -> int:
        if key_color == "red":
            return self.COLOR_ITEM_KEY_RED
        if key_color == "blue":
            return self.COLOR_ITEM_KEY_BLUE
        if key_color == "yellow":
            return self.COLOR_ITEM_KEY_YELLOW
        return self.COLOR_ENEMY_WHITE