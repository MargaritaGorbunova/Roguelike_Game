#!/usr/bin/env python3
"""
Rogue Game - Main Entry Point

Controller layer in MVC architecture.

Structure:
    App  — top-level application loop: main menu, leaderboard, launching runs.
    Game — a single game run from start to game over.
"""

import curses
import locale
import signal
import sys
import math 
from typing import Any

from domain.entities.player import Player
from domain.entities.game_session import GameSession
from domain.entities.item import ItemType, make_treasure
from domain.services.level_generator import LevelGenerator
from domain.services.combat_service import CombatService
from domain.services.enemy_ai_service import EnemyAIService
from domain.services.fog_of_war_service import FogOfWarService
from data.stats_repository import StatsRepository
from data.save_repository import SaveRepository
from presentation.renderer import GameRenderer
from presentation.renderer_3d import Renderer3D  
from presentation.input_handler import InputHandler


# ======================================================================== #
#  App — верхний уровень: меню, таблица рекордов, запуск забегов           #
# ======================================================================== #

class App:
    """
    Top-level application controller.

    Owns the main menu loop and decides what to do next:
    start a new game, show the leaderboard, or exit.
    """

    def __init__(self, screen: Any) -> None:
        self.screen        = screen
        self.renderer      = GameRenderer(screen)
        self.input_handler = InputHandler(screen)
        self.stats_repo    = StatsRepository()
        self.save_repo     = SaveRepository()
        self._current_game = None  # ссылка на активный Game для аварийного сохранения

    def run(self) -> None:
        """Application main loop."""
        while True:
            has_save = self.save_repo.has_save()
            choice   = self.renderer.show_main_menu(show_continue=has_save)

            if has_save:
                if choice == 0:    # Продолжить игру
                    self._run_continue()
                elif choice == 1:  # Новая игра
                    self._run_new_game()
                elif choice == 2:  # Таблица рекордов
                    records = self.stats_repo.load_all()
                    self.renderer.show_leaderboard(records)
                else:              # Выход
                    break
            else:
                if choice == 0:    # Новая игра
                    self._run_new_game()
                elif choice == 1:  # Таблица рекордов
                    records = self.stats_repo.load_all()
                    self.renderer.show_leaderboard(records)
                else:              # Выход
                    break

    def _run_continue(self) -> None:
        """Load the saved game and resume it."""
        session = self.save_repo.load()
        if session is None:
            # Файл повреждён — стираем и идём в новую игру
            self.save_repo.delete_save()
            self._run_new_game()
            return

        # Удаляем сохранение сразу после загрузки (чтобы не было двух копий)
        self.save_repo.delete_save()

        game = Game(
            screen        = self.screen,
            renderer      = self.renderer,
            input_handler = self.input_handler,
            stats_repo    = self.stats_repo,
            save_repo     = self.save_repo,
            session       = session,
        )
        self._current_game = game
        game.run()
        self._current_game = None

    def _run_new_game(self) -> None:
        """Ask for a nickname, run one full game, handle the result."""
        self.screen.clear()
        self.screen.refresh()
        nickname = self.input_handler.read_nickname()

        game = Game(
            screen        = self.screen,
            renderer      = self.renderer,
            input_handler = self.input_handler,
            stats_repo    = self.stats_repo,
            save_repo     = self.save_repo,
            nickname      = nickname,
        )
        self._current_game = game
        game.run()
        self._current_game = None


# ======================================================================== #
#  Game — один забег от старта до game over                                #
# ======================================================================== #

class Game:
    """
    Single game run controller.

    Handles one full playthrough. The Q-menu can end the run early with
    different outcomes — see _handle_quit_menu() for the branching logic.
    """

    def __init__(
        self,
        screen: Any,
        renderer: GameRenderer,
        input_handler: InputHandler,
        stats_repo: StatsRepository,
        save_repo: SaveRepository,
        nickname: str = "Anonymous",
        session: GameSession = None,
    ) -> None:
        self.screen        = screen
        self.renderer_2d   = renderer  
        self.renderer_3d   = Renderer3D(screen)  
        self.input_handler = input_handler
        self.stats_repo    = stats_repo
        self.save_repo     = save_repo
        self.use_3d        = False  
        
        if session is not None:
            self.game_session = session
            player = session.get_player()
            level  = session.get_current_level()
            self.renderer_2d.update_camera(
                player.get_position()[0], player.get_position()[1],
                level.width, level.height,
            )
        else:
            self._initialize_game(nickname)

    def _initialize_game(self, nickname: str) -> None:
        """Create initial game state."""
        level_generator = LevelGenerator(level_number=1)
        level           = level_generator.generate_level()

        start_pos = level.start_room.get_center() if level.start_room else (10, 10)
        player    = Player(position=start_pos)

        self.game_session = GameSession(
            player=player,
            level=level,
            nickname=nickname,
        )

        self.renderer_2d.update_camera(
            player.get_position()[0], player.get_position()[1],
            level.width, level.height,
        )

        FogOfWarService.update(level, player)

    # ------------------------------------------------------------------ #
    #  Helper for messages                                                 #
    # ------------------------------------------------------------------ #

    def _add_message(self, text: str) -> None:
        """Добавить сообщение в лог (для 2D и 3D режимов)"""
        self.renderer_2d.show_message(text)
        if hasattr(self, 'renderer_3d'):
            self.renderer_3d.add_message(text)

    # ------------------------------------------------------------------ #
    #  Main loop                                                           #
    # ------------------------------------------------------------------ #

    def run(self) -> None:
        """Main game loop."""
        while not self.game_session.is_game_over():
            if self.use_3d:
                self.renderer_3d.render(
                    self.game_session.get_current_level(),
                    self.game_session.get_player()
                )
            else:
                self.renderer_2d.render(self.game_session)

            command = self.input_handler.get_input()
            if command is None:
                continue

            turn_taken = False

            if command == InputHandler.TOGGLE_3D:
                self.use_3d = not self.use_3d
                self.input_handler.mode_3d = self.use_3d
                
                if not self.use_3d:
                    player = self.game_session.get_player()
                    px, py = player.get_position()
                    new_x = int(round(px))
                    new_y = int(round(py))
                    player.set_position(new_x, new_y)
                    level = self.game_session.get_current_level()
                    self.renderer_2d.update_camera(new_x, new_y, level.width, level.height)
                
                continue

            if self.use_3d:
                turn_taken = self._handle_3d_command(command)
            else:
                turn_taken = self._handle_2d_command(command)

            if turn_taken:
                self._tick_world()

        player  = self.game_session.get_player()
        victory = player.is_alive()
        reason  = (
            GameRenderer.REASON_VICTORY if victory
            else GameRenderer.REASON_DIED
        )
        self._finish_run(reason=reason, show_game_over=True)
    
    # ------------------------------------------------------------------ #
    #  3D Command Handling                                                  #
    # ------------------------------------------------------------------ #

    def _handle_3d_command(self, command) -> bool:
        """Обработка команд в 3D режиме"""
        player = self.game_session.get_player()
        level = self.game_session.get_current_level()
        
        if command == InputHandler.MOVE_FORWARD:
            return self._move_3d(player, level, 1)
        
        elif command == InputHandler.MOVE_BACKWARD:
            return self._move_3d(player, level, -1)
        
        elif command == InputHandler.ROTATE_LEFT:
            player.rotate(-0.1)  
            return False  
        
        elif command == InputHandler.ROTATE_RIGHT:
            player.rotate(0.1)   
            return False  
        
        elif command == InputHandler.INTERACT:
            self._try_interact()
            return True
        
        elif command == InputHandler.USE_WEAPON:
            return self._handle_use_weapon()
        
        elif command == InputHandler.USE_FOOD:
            return self._handle_use_food()
        
        elif command == InputHandler.USE_ELIXIR:
            return self._handle_use_elixir()
        
        elif command == InputHandler.USE_SCROLL:
            return self._handle_use_scroll()
        
        elif command == InputHandler.QUIT:
            quit_handled = self._handle_quit_menu()
            if quit_handled:
                return True
            return False
        
        elif command == InputHandler.SHOW_STATS:
            self.renderer_2d.show_stats_popup(self.game_session)
            self._wait_any_key()
            return False
        
        elif command == InputHandler.TOGGLE_FOG:
            self._handle_toggle_fog()
            return False
        
        return False

    def _move_3d(self, player, level, direction):
        """Движение в 3D режиме"""
        angle = player.get_angle()
        dx = math.cos(angle) * direction * 0.5
        dy = math.sin(angle) * direction * 0.5
        
        px, py = player.get_position()
        new_x = px + dx
        new_y = py + dy
        
        # Проверяем клетку, в которую идём
        ix, iy = int(new_x), int(new_y)
        if level.is_locked_door(ix, iy):
            color = level.get_locked_door_color(ix, iy) or ""
            if player.use_key(color):
                level.unlock_door(ix, iy)
                self._add_message(f"Открыл {color} дверь (ключ израсходован).")
            else:
                self._add_message(f"Нужен {color} ключ.")
                return False
        
        # Проверяем, есть ли враг на этой клетке
        enemy = level.get_enemy_at(ix, iy)
        if enemy is not None:
            return self._handle_player_attack(enemy)
        
        # Проверяем, есть ли предмет на этой клетке
        item = level.get_item_at(ix, iy)
        if item is not None and direction == 1:  
            if item.item_type == ItemType.KEY:
                if player.add_key(item.key_color):
                    level.remove_item_at(ix, iy)
                    self._add_message(f"Подобрал ключ: {item.key_color}")
            elif player.pick_up(item):
                level.remove_item_at(ix, iy)
                self._add_message(f"Подобрал: {item.name}")
            else:
                self._add_message(f"Рюкзак полон — не удалось подобрать {item.name}")
        
        # Проверяем столкновение со стенами
        if not level.is_wall(ix, iy):
            player.set_position(new_x, new_y)
            
            FogOfWarService.update(level, player)
            
            if level.exit_pos and (ix, iy) == level.exit_pos:
                self._advance_to_next_level()
            
            return True
        
        return False

    # ------------------------------------------------------------------ #
    #  2D Command Handling                                                  #
    # ------------------------------------------------------------------ #

    def _handle_2d_command(self, command) -> bool:
        """Обработка команд в 2D режиме (старый код)"""
        if command == InputHandler.QUIT:
            quit_handled = self._handle_quit_menu()
            if quit_handled:
                return True
            return False
        
        elif command == InputHandler.SHOW_STATS:
            self.renderer_2d.show_stats_popup(self.game_session)
            self._wait_any_key()
            return False
        
        elif command == InputHandler.TOGGLE_FOG:
            self._handle_toggle_fog()
            return False
        
        elif command == InputHandler.INTERACT:
            self._try_interact()
            return True
        
        elif command == InputHandler.USE_WEAPON:
            return self._handle_use_weapon()
        
        elif command == InputHandler.USE_FOOD:
            return self._handle_use_food()
        
        elif command == InputHandler.USE_ELIXIR:
            return self._handle_use_elixir()
        
        elif command == InputHandler.USE_SCROLL:
            return self._handle_use_scroll()
        
        elif command == InputHandler.WAIT:
            return True
        
        else:
            direction = self.input_handler.get_direction(command)
            if direction:
                return self._handle_movement(direction)
        
        return False

    # ------------------------------------------------------------------ #
    #  Fog of War toggle                                                   #
    # ------------------------------------------------------------------ #

    def _handle_toggle_fog(self) -> None:
        """Переключить туман войны (отладочная функция, ход не тратится)."""
        level = self.game_session.get_current_level()
        level.fog_enabled = not level.fog_enabled
        status = "включён" if level.fog_enabled else "выключен"
        self._add_message(f"[DEBUG] Туман войны {status}")

    # ------------------------------------------------------------------ #
    #  Q-menu                                                              #
    # ------------------------------------------------------------------ #

    def _handle_quit_menu(self) -> bool:
        """
        Show the Q-menu and execute the chosen action.

        Returns True if the game loop should stop, False to continue.

        Options:
            0 — Сохранить игру           → сохраняем, остаёмся в игре
            1 — Сохранить и выйти в меню → сохраняем → возврат в меню
            2 — Выйти в меню             → GAME OVER экран → меню (без сохранения)
            3 — Выйти из игры            → закрыть приложение (без сохранения)
            4 — Отмена / Esc             → вернуться в игру
        """
        choice = self.renderer_2d.show_quit_menu()

        if choice == 0:
            self.save_repo.save(self.game_session)
            self.renderer_2d._draw_popup([
                " Игра сохранена ",
                "",
                "  Прогресс записан.",
                "",
                "  Любая клавиша — продолжить",
            ])
            self._wait_any_key()
            return False

        if choice == 1:
            self.save_repo.save(self.game_session)
            return True

        if choice == 2:
            self._finish_run(reason=GameRenderer.REASON_QUIT, show_game_over=True)
            return True

        if choice == 3:
            self._finish_run(reason=GameRenderer.REASON_QUIT, show_game_over=False)
            sys.exit(0)

        return False

    def _finish_run(self, reason: str, show_game_over: bool) -> None:
        """
        Finalise stats, save to the leaderboard, optionally show the
        end-of-run screen.
        """
        session = self.game_session
        player  = session.get_player()
        stats   = session.get_stats()

        if stats.duration_seconds > 0:
            return

        victory = reason == GameRenderer.REASON_VICTORY
        stats.finish(
            victory=victory,
            treasure=player.backpack.get_treasure_value(),
        )
        self.stats_repo.save(stats)

        if show_game_over:
            self.renderer_2d.show_game_over(session, reason=reason)

    # ------------------------------------------------------------------ #
    #  World tick                                                          #
    # ------------------------------------------------------------------ #

    def _tick_world(self) -> None:
        player = self.game_session.get_player()
        level  = self.game_session.get_current_level()
        stats  = self.game_session.get_stats()

        enemy_messages = EnemyAIService.process_turn(level, player)
        for msg in enemy_messages:
            if "бьёт тебя" in msg:
                stats.hits_taken += 1
            self._add_message(msg)

        expired = player.tick_effects()
        for message in expired:
            self._add_message(message)

    # ------------------------------------------------------------------ #
    #  Movement                                                            #
    # ------------------------------------------------------------------ #

    def _handle_movement(self, direction: tuple) -> bool:
        player = self.game_session.get_player()
        level  = self.game_session.get_current_level()

        px, py = player.get_position()
        new_x  = px + direction[0]
        new_y  = py + direction[1]

        enemy = level.get_enemy_at(new_x, new_y)
        if enemy is not None:
            return self._handle_player_attack(enemy)
        if level.is_locked_door(new_x, new_y):
            color = level.get_locked_door_color(new_x, new_y) or ""
            if player.use_key(color):
                level.unlock_door(new_x, new_y)
                self._add_message(f"Открыл {color} дверь (ключ израсходован).")
            else:
                self._add_message(f"Нужен {color} ключ.")
                return False

        if not level.is_walkable(new_x, new_y):
            return False

        player.set_position(new_x, new_y)
        self.renderer_2d.update_camera(new_x, new_y, level.width, level.height)

        FogOfWarService.update(level, player)

        if level.exit_pos and level.exit_pos == (new_x, new_y):
            return True

        self._try_pick_up_item(new_x, new_y)
        return True

    def _handle_player_attack(self, enemy) -> bool:
        player = self.game_session.get_player()
        level  = self.game_session.get_current_level()
        stats  = self.game_session.get_stats()

        stats.attacks_made += 1

        result = CombatService.resolve_attack(attacker=player, defender=enemy)

        if result.hit:
            msg = f"Ты бьёшь {enemy.enemy_type.value} на {result.damage} урона! (HP: {enemy.get_health()}/{enemy.get_max_health()})"
            self._add_message(msg)
        else:
            msg = f"Ты промахиваешься по {enemy.enemy_type.value}!"
            self._add_message(msg)

        if not enemy.is_alive():
            gold = CombatService.calc_treasure_drop(enemy)
            level.remove_enemy(enemy)
            treasure = make_treasure(name="Gold", value=gold)
            player.pick_up(treasure)
            stats.enemies_killed += 1
            self._add_message(f"{enemy.enemy_type.value.capitalize()} убит! +{gold} золота.")

        return True

    def _try_pick_up_item(self, x: int, y: int) -> None:
        player = self.game_session.get_player()
        level  = self.game_session.get_current_level()

        item = level.get_item_at(x, y)
        if item is None:
            return

        if item.item_type == ItemType.KEY:
            if player.add_key(item.key_color):
                level.remove_item_at(x, y)
                self._add_message(f"Подобрал ключ: {item.key_color}")
            return
        if player.pick_up(item):
            level.remove_item_at(x, y)
            self._add_message(f"Подобрал: {item.name}")
        else:
            self._add_message(f"Рюкзак полон — не удалось подобрать {item.name}")

    # ------------------------------------------------------------------ #
    #  Interaction (Enter key)                                             #
    # ------------------------------------------------------------------ #

    def _try_interact(self) -> None:
        player = self.game_session.get_player()
        level  = self.game_session.get_current_level()

        if level.exit_pos and level.exit_pos == player.get_position():
            self._advance_to_next_level()

    def _advance_to_next_level(self) -> None:
        next_level = self.game_session.advance_to_next_level()
        if next_level is None:
            return

        player = self.game_session.get_player()

        FogOfWarService.update(next_level, player)

        self.renderer_2d.update_camera(
            player.get_position()[0], player.get_position()[1],
            next_level.width, next_level.height,
        )
        self._add_message(f"Спуск на уровень {self.game_session.get_level_number()}!")

    # ------------------------------------------------------------------ #
    #  Item use — weapon (H)                                               #
    # ------------------------------------------------------------------ #

    def _handle_use_weapon(self) -> bool:
        player  = self.game_session.get_player()
        weapons = player.backpack.get_items(ItemType.WEAPON)

        # Используем 2D рендерер для меню (в любом режиме)
        if not self.use_3d:
            self.renderer_2d.render(self.game_session)
        self.renderer_2d.show_item_menu(
            title="Выбери оружие (0 — снять)",
            items=weapons,
            show_unequip=True,
        )

        slot_key = self.input_handler.wait_for_slot(max_slot=len(weapons))
        if slot_key is None:
            return False

        if slot_key == 0:
            dropped = player.backpack.unequip_weapon()
            if dropped is None:
                self._add_message("Оружие и так не экипировано.")
                return False
            self._drop_item_near_player(dropped)
            self._add_message(f"Снял оружие: {dropped.name}")
        else:
            index = slot_key - 1
            new_weapon, old_weapon = player.backpack.equip_weapon(index)
            if new_weapon is None:
                self._add_message("Неверный слот.")
                return False
            msg = f"Экипировал: {new_weapon.name}"
            if old_weapon:
                msg += f" (убрал в рюкзак: {old_weapon.name})"
            self._add_message(msg)

        return True

    def _drop_item_near_player(self, item) -> None:
        player = self.game_session.get_player()
        level  = self.game_session.get_current_level()
        px, py = player.get_position()

        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = px + dx, py + dy
                if level.is_walkable(nx, ny) and level.get_item_at(nx, ny) is None:
                    level.place_item(item, nx, ny)
                    return

    # ------------------------------------------------------------------ #
    #  Item use — food (J)                                                 #
    # ------------------------------------------------------------------ #

    def _handle_use_food(self) -> bool:
        player = self.game_session.get_player()
        foods  = player.backpack.get_items(ItemType.FOOD)

        if not self.use_3d:
            self.renderer_2d.render(self.game_session)
        self.renderer_2d.show_item_menu(title="Съесть еду", items=foods)

        slot_key = self.input_handler.wait_for_slot(max_slot=len(foods))
        if slot_key is None or slot_key == 0:
            return False

        item = player.backpack.use_food(slot_key - 1)
        if item is None:
            self._add_message("Неверный слот.")
            return False

        healed = player.heal(item.health_restore)
        self.game_session.get_stats().food_eaten += 1
        self._add_message(f"Съел {item.name} — восстановлено {healed} HP.")
        return True

    # ------------------------------------------------------------------ #
    #  Item use — elixir (K)                                               #
    # ------------------------------------------------------------------ #

    def _handle_use_elixir(self) -> bool:
        player  = self.game_session.get_player()
        elixirs = player.backpack.get_items(ItemType.ELIXIR)

        if not self.use_3d:
            self.renderer_2d.render(self.game_session)
        self.renderer_2d.show_item_menu(title="Выпить эликсир", items=elixirs)

        slot_key = self.input_handler.wait_for_slot(max_slot=len(elixirs))
        if slot_key is None or slot_key == 0:
            return False

        item = player.backpack.use_elixir(slot_key - 1)
        if item is None:
            self._add_message("Неверный слот.")
            return False

        player.apply_elixir(item)
        self.game_session.get_stats().elixirs_used += 1

        parts = []
        if item.max_health_bonus: parts.append(f"макс. HP +{item.max_health_bonus}")
        if item.dexterity_bonus:  parts.append(f"ЛОВ +{item.dexterity_bonus}")
        if item.strength_bonus:   parts.append(f"СИЛ +{item.strength_bonus}")
        effect = ", ".join(parts) if parts else "ничего не произошло"

        self._add_message(f"Эликсир: {item.name} — {effect} на {item.duration_turns} ходов.")
        return True

    # ------------------------------------------------------------------ #
    #  Item use — scroll (E)                                               #
    # ------------------------------------------------------------------ #

    def _handle_use_scroll(self) -> bool:
        player  = self.game_session.get_player()
        scrolls = player.backpack.get_items(ItemType.SCROLL)

        if not self.use_3d:
            self.renderer_2d.render(self.game_session)
        self.renderer_2d.show_item_menu(title="Прочитать свиток", items=scrolls)

        slot_key = self.input_handler.wait_for_slot(max_slot=len(scrolls))
        if slot_key is None or slot_key == 0:
            return False

        item = player.backpack.use_scroll(slot_key - 1)
        if item is None:
            self._add_message("Неверный слот.")
            return False

        self._apply_scroll(item)
        self.game_session.get_stats().scrolls_read += 1
        return True

    def _apply_scroll(self, item) -> None:
        player = self.game_session.get_player()
        parts  = []

        if item.max_health_bonus:
            player.set_max_health(player.get_max_health() + item.max_health_bonus)
            parts.append(f"макс. HP +{item.max_health_bonus}")

        if item.dexterity_bonus:
            player.set_dexterity(player.get_dexterity() + item.dexterity_bonus)
            parts.append(f"ЛОВ +{item.dexterity_bonus}")

        if item.strength_bonus:
            player.set_strength(player.get_strength() + item.strength_bonus)
            parts.append(f"СИЛ +{item.strength_bonus}")

        effect = ", ".join(parts) if parts else "ничего не произошло"
        self._add_message(f"Свиток: {item.name} — {effect} навсегда.")

    # ------------------------------------------------------------------ #
    #  Helpers                                                             #
    # ------------------------------------------------------------------ #

    def _wait_any_key(self) -> None:
        """Block until any key is pressed."""
        self.screen.nodelay(False)
        self.screen.timeout(-1)
        try:
            self.screen.get_wch()
        except curses.error:
            pass
        self.screen.nodelay(True)
        self.screen.timeout(100)


# ======================================================================== #
#  Entry point                                                              #
# ======================================================================== #

def main_loop(screen: Any) -> None:
    app = App(screen)

    def _emergency_save(signum, frame):
        """Сохраняем игру при внезапном закрытии терминала или kill-сигнале."""
        if hasattr(app, 'save_repo') and hasattr(app, '_current_game'):
            game = app._current_game
            if game is not None and not game.game_session.is_game_over():
                app.save_repo.save(game.game_session)
        # endwin() выполнит curses.wrapper в finally — не дублировать.
        sys.exit(0)

    signal.signal(signal.SIGHUP,  _emergency_save)  # терминал закрыт
    signal.signal(signal.SIGTERM, _emergency_save)  # kill / системное завершение

    app.run()


def main() -> None:
    locale.setlocale(locale.LC_ALL, '')
    curses.wrapper(main_loop)
    print("Спасибо за игру!")


if __name__ == "__main__":
    main()