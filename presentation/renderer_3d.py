import curses
import math
from domain.entities.item import ItemType


class Renderer3D:
    def __init__(self, screen):
        self.screen = screen
        self._update_screen_size()
        
        self.fov = math.pi / 3
        self.max_depth = 15
        
        self.minimap_size = 15
        self.minimap_x = 2
        self.minimap_y = 2
        
        self.frame_counter = 0
        
        self.messages = []
        self.max_messages = 5
        
        self._init_colors()
    
    def _update_screen_size(self):
        try:
            self.screen_height, self.screen_width = self.screen.getmaxyx()
        except:
            self.screen_height = 24
            self.screen_width = 80
    
    def _init_colors(self):
        try:
            curses.start_color()
            curses.init_pair(1, curses.COLOR_CYAN, curses.COLOR_BLACK)
            curses.init_pair(2, curses.COLOR_WHITE, curses.COLOR_BLACK)
            curses.init_pair(3, curses.COLOR_YELLOW, curses.COLOR_BLACK)
            curses.init_pair(4, curses.COLOR_RED, curses.COLOR_BLACK)
            curses.init_pair(5, curses.COLOR_GREEN, curses.COLOR_BLACK)
            curses.init_pair(6, curses.COLOR_MAGENTA, curses.COLOR_BLACK)
            curses.init_pair(7, curses.COLOR_WHITE, curses.COLOR_BLACK)
            curses.init_pair(8, curses.COLOR_WHITE, curses.COLOR_BLACK)
            curses.init_pair(9, curses.COLOR_YELLOW, curses.COLOR_BLACK)
            
            curses.init_pair(10, curses.COLOR_GREEN, curses.COLOR_BLACK)
            curses.init_pair(11, curses.COLOR_RED, curses.COLOR_BLACK)
            curses.init_pair(12, curses.COLOR_WHITE, curses.COLOR_BLACK)
            curses.init_pair(13, curses.COLOR_YELLOW, curses.COLOR_BLACK)
            curses.init_pair(14, curses.COLOR_BLUE, curses.COLOR_BLACK)
        except:
            pass
    
    def _safe_addch(self, y, x, char, color=0):
        try:
            if 0 <= y < self.screen_height and 0 <= x < self.screen_width:
                self.screen.addch(y, x, char, color)
        except:
            pass
    
    def add_message(self, text):
        self.messages.append(text)
        if len(self.messages) > self.max_messages:
            self.messages.pop(0)
    
    def render(self, level, player):
        self._update_screen_size()
        self.screen.clear()
        
        self.frame_counter = (self.frame_counter + 1) % 30
        
        px, py = player.get_position()
        angle = player.get_angle()
        
        self._render_3d_view(level, px, py, angle)
        self._render_minimap(level, player)
        self._render_hud(player, level)
        
        self.screen.refresh()
    
    def _render_3d_view(self, level, px, py, angle):
        if self.screen_width <= 0 or self.screen_height <= 0:
            return
            
        start_angle = angle - self.fov / 2
        step = self.fov / self.screen_width
        
        columns = []
        
        for col in range(self.screen_width):
            ray_angle = start_angle + col * step
            
            wall_distance = self._cast_ray(level, px, py, ray_angle)
            enemy, enemy_distance = self._cast_ray_to_enemy(level, px, py, ray_angle, wall_distance)
            item, item_distance = self._cast_ray_to_item(level, px, py, ray_angle, wall_distance)
            
            nearest_distance = wall_distance
            nearest_type = 'wall'
            nearest_obj = None
            
            if enemy_distance is not None and enemy_distance < nearest_distance:
                nearest_distance = enemy_distance
                nearest_type = 'enemy'
                nearest_obj = enemy
            elif item_distance is not None and item_distance < nearest_distance:
                nearest_distance = item_distance
                nearest_type = 'item'
                nearest_obj = item
            
            columns.append({
                'distance': nearest_distance,
                'type': nearest_type,
                'obj': nearest_obj,
                'col': col
            })
        
        half_screen = self.screen_height // 2
        for row in range(self.screen_height):
            for col in range(self.screen_width):
                if row < half_screen - 2:
                    self._safe_addch(row, col, '~', curses.color_pair(1))
                elif row < half_screen + 2:
                    self._safe_addch(row, col, '-', curses.color_pair(3))
                else:
                    self._safe_addch(row, col, '.', curses.color_pair(3))
        
        for col_data in columns:
            if col_data['type'] == 'wall' and col_data['distance'] < self.max_depth:
                col = col_data['col']
                distance = col_data['distance']
                
                wall_height = int(self.screen_height / (distance * 0.6))
                wall_height = min(wall_height, self.screen_height)
                wall_start = max(0, (self.screen_height - wall_height) // 2)
                wall_end = min(self.screen_height, wall_start + wall_height)
                
                if distance < 3:
                    wall_char = '█'
                    color = curses.color_pair(2) | curses.A_BOLD
                elif distance < 6:
                    wall_char = '▓'
                    color = curses.color_pair(2) | curses.A_BOLD
                elif distance < 10:
                    wall_char = '▒'
                    color = curses.color_pair(7)
                else:
                    wall_char = '░'
                    color = curses.color_pair(8)
                
                for row in range(wall_start, wall_end):
                    self._safe_addch(row, col, wall_char, color)
        
        for col_data in columns:
            if col_data['type'] == 'item' and col_data['distance'] < self.max_depth:
                col = col_data['col']
                distance = col_data['distance']
                
                obj_height = int(self.screen_height / (distance * 0.6))
                obj_height = min(obj_height, self.screen_height)
                obj_start = max(0, (self.screen_height - obj_height) // 2)
                obj_end = min(self.screen_height, obj_start + obj_height)
                
                if distance < 3:
                    obj_char = '★'
                    color = curses.color_pair(9) | curses.A_BOLD
                elif distance < 6:
                    obj_char = '☆'
                    color = curses.color_pair(9)
                else:
                    obj_char = '*'
                    color = curses.color_pair(9)
                
                for row in range(obj_start, obj_end):
                    self._safe_addch(row, col, obj_char, color)
        
        enemies_to_draw = {}
        for col_data in columns:
            if col_data['type'] == 'enemy' and col_data['distance'] < self.max_depth:
                enemy = col_data['obj']
                if enemy not in enemies_to_draw:
                    enemies_to_draw[enemy] = []
                enemies_to_draw[enemy].append(col_data)
        
        for enemy, cols in enemies_to_draw.items():
            if not cols:
                continue
            
            if not enemy.is_alive():
                continue
            
            avg_distance = sum(c['distance'] for c in cols) / len(cols)
            min_col = min(c['col'] for c in cols)
            max_col = max(c['col'] for c in cols)
            center_col = (min_col + max_col) // 2
            
            square_size = int(self.screen_height / (avg_distance * 0.2))
            square_size = min(square_size, self.screen_height)
            square_size = max(square_size, 3)
            
            start_y = max(0, (self.screen_height - square_size) // 2)
            end_y = min(self.screen_height, start_y + square_size)
            
            start_x = max(0, center_col - square_size // 2)
            end_x = min(self.screen_width, center_col + square_size // 2)
            
            enemy_color_pairs = {
                'z': 10,
                'v': 11,
                'g': 12,
                'o': 13,
                's': 14,
                'm': 12,
            }
            color_pair_num = enemy_color_pairs.get(enemy.symbol, 4)
            
            if self.frame_counter < 10:
                color = curses.color_pair(color_pair_num) | curses.A_BOLD
            elif self.frame_counter < 20:
                color = curses.color_pair(color_pair_num)
            else:
                color = curses.color_pair(color_pair_num) | curses.A_BOLD
            
            health_percent = enemy.get_health() / enemy.get_max_health()
            is_dying = health_percent < 0.3
            
            if is_dying:
                if self.frame_counter % 4 < 2:
                    color = curses.color_pair(color_pair_num) | curses.A_DIM
                else:
                    color = curses.color_pair(color_pair_num)
            
            for y in range(start_y, end_y):
                for x in range(start_x, end_x):
                    is_edge = (y == start_y or y == end_y - 1 or x == start_x or x == end_x - 1)
                    
                    if is_edge:
                        self._safe_addch(y, x, '█', color)
                    else:
                        self._safe_addch(y, x, '▓', color)
    
    def _cast_ray(self, level, px, py, angle):
        dx = math.cos(angle)
        dy = math.sin(angle)
        
        x, y = px, py
        
        for step in range(self.max_depth * 10):
            x += dx * 0.1
            y += dy * 0.1
            
            ix, iy = int(x), int(y)
            
            if ix < 0 or ix >= level.width or iy < 0 or iy >= level.height:
                return self.max_depth
            
            if level.is_wall(ix, iy):
                distance = math.sqrt((x - px) ** 2 + (y - py) ** 2)
                return distance
        
        return self.max_depth
    
    def _cast_ray_to_enemy(self, level, px, py, angle, max_distance):
        dx = math.cos(angle)
        dy = math.sin(angle)
        
        closest_enemy = None
        closest_distance = max_distance
        
        for enemy in level.enemies:
            if not enemy.is_alive():
                continue
            
            ex, ey = enemy.get_position()
            
            edx = ex - px
            edy = ey - py
            distance = math.sqrt(edx**2 + edy**2)
            
            if distance >= max_distance:
                continue
            
            ray_len = math.sqrt(dx**2 + dy**2)
            if ray_len > 0:
                ray_nx = dx / ray_len
                ray_ny = dy / ray_len
            else:
                ray_nx, ray_ny = 1, 0
            
            enemy_nx = edx / distance if distance > 0 else 0
            enemy_ny = edy / distance if distance > 0 else 0
            
            dot = ray_nx * enemy_nx + ray_ny * enemy_ny
            
            if dot > 0.9:
                if self._is_path_clear(level, px, py, ex, ey):
                    if distance < closest_distance:
                        closest_distance = distance
                        closest_enemy = enemy
        
        return closest_enemy, closest_distance if closest_enemy else None
    
    def _cast_ray_to_item(self, level, px, py, angle, max_distance):
        dx = math.cos(angle)
        dy = math.sin(angle)
        
        closest_item = None
        closest_distance = max_distance
        
        for (ix, iy), item in level.items.items():
            idx = ix - px
            idy = iy - py
            distance = math.sqrt(idx**2 + idy**2)
            
            if distance >= max_distance:
                continue
            
            ray_len = math.sqrt(dx**2 + dy**2)
            if ray_len > 0:
                ray_nx = dx / ray_len
                ray_ny = dy / ray_len
            else:
                ray_nx, ray_ny = 1, 0
            
            item_nx = idx / distance if distance > 0 else 0
            item_ny = idy / distance if distance > 0 else 0
            
            dot = ray_nx * item_nx + ray_ny * item_ny
            
            if dot > 0.9:
                if self._is_path_clear(level, px, py, ix, iy):
                    if distance < closest_distance:
                        closest_distance = distance
                        closest_item = item
        
        return closest_item, closest_distance if closest_item else None
    
    def _is_path_clear(self, level, px, py, tx, ty):
        dx = tx - px
        dy = ty - py
        distance = math.sqrt(dx**2 + dy**2)
        
        if distance < 0.1:
            return True
        
        steps = int(distance * 10)
        if steps == 0:
            return True
        
        step_x = dx / steps
        step_y = dy / steps
        
        x, y = px, py
        for _ in range(steps):
            x += step_x
            y += step_y
            ix, iy = int(x), int(y)
            if level.is_wall(ix, iy):
                return False
        
        return True
    
    def _render_minimap(self, level, player):
        px, py = player.get_position()
        px_int, py_int = int(px), int(py)
        
        if self.minimap_y + self.minimap_size >= self.screen_height:
            return
        if self.minimap_x + self.minimap_size >= self.screen_width:
            return
        
        try:
            self.screen.addstr(self.minimap_y - 1, self.minimap_x - 1, "┌" + "─" * self.minimap_size + "┐")
            self.screen.addstr(self.minimap_y + self.minimap_size, self.minimap_x - 1, "└" + "─" * self.minimap_size + "┘")
            for i in range(self.minimap_size):
                self.screen.addstr(self.minimap_y + i, self.minimap_x - 1, "│")
                self.screen.addstr(self.minimap_y + i, self.minimap_x + self.minimap_size, "│")
        except:
            pass
        
        half_size = self.minimap_size // 2
        
        for y in range(self.minimap_size):
            for x in range(self.minimap_size):
                map_x = px_int - half_size + x
                map_y = py_int - half_size + y
                
                if map_x < 0 or map_x >= level.width or map_y < 0 or map_y >= level.height:
                    continue
                
                screen_x = self.minimap_x + x
                screen_y = self.minimap_y + y
                
                if level.is_wall(map_x, map_y):
                    self._safe_addch(screen_y, screen_x, '#', curses.color_pair(2))
                elif level.exit_pos and (map_x, map_y) == level.exit_pos:
                    self._safe_addch(screen_y, screen_x, '>', curses.color_pair(6))
                else:
                    self._safe_addch(screen_y, screen_x, '.', curses.color_pair(3))
        
        for enemy in level.enemies:
            if not enemy.is_alive():
                continue
            ex, ey = enemy.get_position()
            dx = ex - px_int
            dy = ey - py_int
            
            if abs(dx) <= half_size and abs(dy) <= half_size:
                x = self.minimap_x + half_size + dx
                y = self.minimap_y + half_size + dy
                if 0 <= x < self.screen_width and 0 <= y < self.screen_height:
                    symbols = {
                        'z': 'Z', 'v': 'V', 'g': 'G', 'o': 'O', 's': 'S', 'm': 'M',
                    }
                    symbol = symbols.get(enemy.symbol, '?')
                    self._safe_addch(y, x, symbol, curses.color_pair(4))
        
        for (ix, iy), item in level.items.items():
            dx = ix - px_int
            dy = iy - py_int
            if abs(dx) <= half_size and abs(dy) <= half_size:
                x = self.minimap_x + half_size + dx
                y = self.minimap_y + half_size + dy
                if 0 <= x < self.screen_width and 0 <= y < self.screen_height:
                    self._safe_addch(y, x, '*', curses.color_pair(9))
        
        player_x = self.minimap_x + half_size
        player_y = self.minimap_y + half_size
        self._safe_addch(player_y, player_x, '@', curses.color_pair(5) | curses.A_BOLD)
    
    def _render_hud(self, player, level):
        height, width = self.screen_height, self.screen_width
        
        if height < 5:
            return
        
        foods = player.backpack.get_items(ItemType.FOOD)
        elixirs = player.backpack.get_items(ItemType.ELIXIR)
        scrolls = player.backpack.get_items(ItemType.SCROLL)
        weapons = player.backpack.get_items(ItemType.WEAPON)
        
        food_count = len(foods)
        elixir_count = len(elixirs)
        scroll_count = len(scrolls)
        weapon_count = len(weapons)
        
        equipped = player.get_equipped_weapon()
        if equipped:
            weapon_display = f"{equipped.name} (+{equipped.weapon_strength})"
        else:
            weapon_display = "Без оружия"
        keys = sorted(player.keys)
        keys_text = ", ".join(keys) if keys else "нет"
        
        backpack_line = f" Рюкзак:  % Еда:{food_count}  ! Эликсир:{elixir_count}  ? Свиток:{scroll_count}  / Оружие:{weapon_count}  k Ключи:{keys_text}  | Экипировано: {weapon_display}"
        
        status_line = f" Уровень: {level.level_number}/21 | HP: {player.get_health()}/{player.get_max_health()} | СИЛ: {player.get_strength()} | ЛОВ: {player.get_dexterity()} | Золото: {player.backpack.get_treasure_value()}"
        
        try:
            for y in range(height - 5, height):
                for x in range(width):
                    self._safe_addch(y, x, ' ', 0)
            
            frame_color = curses.color_pair(3) | curses.A_DIM
            
            for x in range(width):
                self._safe_addch(height - 5, x, '─', frame_color)
            
            for i, msg in enumerate(self.messages[-self.max_messages:]):
                y = height - 4 - (self.max_messages - i - 1)
                msg_display = msg[:width - 10]
                self.screen.addstr(y, 2, f"  {msg_display}", curses.color_pair(3))
            
            backpack_display = backpack_line[:width - 2]
            self.screen.addstr(height - 2, 1, backpack_display, curses.color_pair(3))
            
            status_display = status_line[:width - 2]
            self.screen.addstr(height - 1, 1, status_display, curses.color_pair(3))
            
            self._safe_addch(height - 5, 0, '┌', frame_color)
            self._safe_addch(height - 5, width - 1, '┐', frame_color)
            
            for y in range(height - 4, height):
                self._safe_addch(y, 0, '│', frame_color)
                self._safe_addch(y, width - 1, '│', frame_color)
            
            self._safe_addch(height, 0, '└', frame_color)
            self._safe_addch(height, width - 1, '┘', frame_color)
            
            hint = "W/S - вперед/назад | A/D - поворот | T - статистика | TAB - 2D вид | Q - меню"
            self.screen.addstr(0, 2, hint[:width-3], curses.color_pair(3) | curses.A_DIM)
            
        except Exception:
            pass