"""Input Handler - Keyboard input processing"""

import curses
from typing import Optional, Tuple, Any


class InputHandler:
    """
    Handles keyboard input and converts to game commands.

    This is part of the View layer in MVC architecture.
    """

    # Movement commands
    MOVE_UP    = "UP"
    MOVE_DOWN  = "DOWN"
    MOVE_LEFT  = "LEFT"
    MOVE_RIGHT = "RIGHT"

    # Action commands
    QUIT       = "QUIT"        # Q — открыть меню паузы
    WAIT       = "WAIT"
    INTERACT   = "INTERACT"    # Enter — использовать выход с уровня
    SHOW_STATS = "SHOW_STATS"  # T — всплывашка со статистикой текущего забега

    # Item commands
    USE_WEAPON = "USE_WEAPON"
    USE_FOOD   = "USE_FOOD"
    USE_ELIXIR = "USE_ELIXIR"
    USE_SCROLL = "USE_SCROLL"

    # Debug commands
    TOGGLE_FOG = "TOGGLE_FOG"  # F — включить/выключить туман войны для тестирования

    # 3D commands
    TOGGLE_3D = 'toggle_3d'
    MOVE_FORWARD = 'move_forward'
    MOVE_BACKWARD = 'move_backward'
    ROTATE_LEFT = 'rotate_left'
    ROTATE_RIGHT = 'rotate_right'

    def __init__(self, screen: Any) -> None:
        self.screen = screen
        self.mode_3d = False

        curses.curs_set(0)
        self.screen.nodelay(True)
        self.screen.timeout(100)

    def _read_key(self) -> Optional[Any]:
        """
        Читает одно нажатие клавиши через get_wch().

        Returns:
            str  — символьная клавиша (включая кириллицу)
            int  — специальная клавиша (стрелки, Enter и т.д.)
            None — таймаут, клавиша не нажата
        """
        try:
            return self.screen.get_wch()
        except curses.error:
            return None

    def get_input(self) -> Optional[str]:
        """
        Read one keypress and return the corresponding command string.

        Returns:
            Command constant or None if no key was pressed.
        """
        key = self._read_key()

        if key is None:
            return None

        # Переключение режима 3D/2D по Tab
        if key in ('\t', 9):
            self.mode_3d = not self.mode_3d
            return self.TOGGLE_3D

        # В 3D режиме используем другое управление
        if self.mode_3d:
            return self._get_3d_input(key)
        
        # В 2D режиме используем обычное управление
        return self._get_2d_input(key)

    def _get_3d_input(self, key: Any) -> Optional[str]:
        """
        Обработка ввода для 3D режима (от первого лица)
        """
        # Движение вперед/назад (W/S)
        if key in ('w', 'W', 'ц', 'Ц'):
            return self.MOVE_FORWARD
        if key in ('s', 'S', 'ы', 'Ы'):
            return self.MOVE_BACKWARD
        
        # Поворот налево/направо (A/D)
        if key in ('a', 'A', 'ф', 'Ф'):
            return self.ROTATE_LEFT
        if key in ('d', 'D', 'в', 'В'):
            return self.ROTATE_RIGHT
        
        # Интерактивные действия
        if key in ('\n', '\r', curses.KEY_ENTER):
            return self.INTERACT
        
        # Предметы
        if key in ('h', 'H', 'р', 'Р'):
            return self.USE_WEAPON
        if key in ('j', 'J', 'о', 'О'):
            return self.USE_FOOD
        if key in ('k', 'K', 'л', 'Л'):
            return self.USE_ELIXIR
        if key in ('e', 'E', 'у', 'У'):
            return self.USE_SCROLL
        
        # Меню паузы
        if key in ('q', 'Q', 'й', 'Й'):
            return self.QUIT
        
        # Туман войны (отладка)
        if key in ('f', 'F', 'а', 'А'):
            return self.TOGGLE_FOG
        
        # Статистика
        # Tab уже используется для переключения режима, поэтому для статистики в 3D используем другой ключ
        # Например, 't' или 'T'
        if key in ('t', 'T', 'е', 'Е'):
            return self.SHOW_STATS
        
        # Ожидание
        if key in (' ', '.'):
            return self.WAIT
        
        return None

    def _get_2d_input(self, key: Any) -> Optional[str]:
        """
        Обработка ввода для 2D режима (вид сверху)
        """
        # Movement (WASD + стрелки + русская раскладка)
        if key in ('w', 'W', curses.KEY_UP,    'ц', 'Ц'):
            return self.MOVE_UP
        if key in ('s', 'S', curses.KEY_DOWN,  'ы', 'Ы'):
            return self.MOVE_DOWN
        if key in ('a', 'A', curses.KEY_LEFT,  'ф', 'Ф'):
            return self.MOVE_LEFT
        if key in ('d', 'D', curses.KEY_RIGHT, 'в', 'В'):
            return self.MOVE_RIGHT

        # Interact — Enter
        if key in ('\n', '\r', curses.KEY_ENTER):
            return self.INTERACT

        # Stats popup — T (как в 3D)
        if key in ('t', 'T', 'е', 'Е'):
            return self.SHOW_STATS

        # Item use (+ русская раскладка)
        if key in ('h', 'H', 'р', 'Р'):
            return self.USE_WEAPON
        if key in ('j', 'J', 'о', 'О'):
            return self.USE_FOOD
        if key in ('k', 'K', 'л', 'Л'):
            return self.USE_ELIXIR
        if key in ('e', 'E', 'у', 'У'):
            return self.USE_SCROLL

        # Меню паузы — Q
        if key in ('q', 'Q', 'й', 'Й'):
            return self.QUIT

        # Туман войны — F (в русской раскладке: А/а — это латинская F)
        if key in ('f', 'F', 'а', 'А'):
            return self.TOGGLE_FOG

        # Wait
        if key in (' ', '.'):
            return self.WAIT

        return None

    def get_direction(self, command: str) -> Optional[Tuple[int, int]]:
        """Convert a movement command to a (dx, dy) vector."""
        directions = {
            self.MOVE_UP:    (0, -1),
            self.MOVE_DOWN:  (0,  1),
            self.MOVE_LEFT:  (-1, 0),
            self.MOVE_RIGHT: (1,  0),
        }
        return directions.get(command)

    def wait_for_slot(self, max_slot: int) -> Optional[int]:
        """
        Block until the player presses a valid slot key or Escape.

        Args:
            max_slot: highest valid slot number (inclusive).

        Returns:
            Slot number (1-based), 0 for "unequip", or None on Escape.
        """
        self.screen.nodelay(False)
        self.screen.timeout(-1)

        result = None
        while True:
            key = self._read_key()

            if key in (27, '\x1b'):   # Esc — отмена
                break

            if isinstance(key, str) and key in '0123456789':
                slot_key = int(key)
                if slot_key <= max_slot:
                    result = slot_key
                    break

        self.screen.nodelay(True)
        self.screen.timeout(100)

        return result

    def read_nickname(self, prompt: str = "Введи никнейм: ") -> str:
        """
        Show a prompt and read a nickname string from the user.

        Backspace supported. Confirmed with Enter.
        Max length 16 characters. Returns "Anonymous" if empty.
        """
        MAX_LEN = 16

        curses.curs_set(1)
        self.screen.nodelay(False)
        self.screen.timeout(-1)

        height, width = self.screen.getmaxyx()
        row = height // 2
        col = (width - len(prompt) - MAX_LEN) // 2

        nickname: list = []

        while True:
            display = prompt + "".join(nickname) + " " * (MAX_LEN - len(nickname))
            try:
                self.screen.addstr(row, col, display, curses.A_BOLD)
                self.screen.move(row, col + len(prompt) + len(nickname))
                self.screen.refresh()
            except curses.error:
                pass

            key = self._read_key()

            if key in ('\n', '\r', curses.KEY_ENTER):
                break

            if key in (curses.KEY_BACKSPACE, '\x7f', '\b', 263):
                if nickname:
                    nickname.pop()

            elif isinstance(key, str) and len(nickname) < MAX_LEN:
                if key.isprintable():
                    nickname.append(key)

        curses.curs_set(0)
        self.screen.nodelay(True)
        self.screen.timeout(100)

        result = "".join(nickname).strip()
        return result if result else "Anonymous"