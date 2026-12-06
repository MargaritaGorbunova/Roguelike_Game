"""Game session entity - manages overall game state"""

from typing import Optional
from domain.entities.player import Player
from domain.entities.level import Level
from domain.entities.run_stats import RunStats
from domain.services.level_generator import LevelGenerator


class GameSession:
    """
    GameSession manages the overall game state.

    Attributes:
        player:        the player character
        current_level: current dungeon level
        level_number:  current level depth (1-21)
        is_running:    whether the game is still active
        stats:         live statistics for the current run
    """

    MAX_LEVELS = 21

    def __init__(self, player: Player, level: Level, nickname: str = "Anonymous") -> None:
        """Initialize game session with player and starting level"""
        self.player        = player
        self.current_level = level
        self.level_number  = 1
        self.is_running    = True
        self.stats         = RunStats(nickname=nickname)
        self.difficulty_bias = 0
        self._level_attacks_start = 0
        self._level_hits_start = 0
        self._level_food_start = 0
        self._level_elixirs_start = 0

    def get_difficulty_bias(self) -> int:
        return self.difficulty_bias

    def get_player(self) -> Player:
        """Return the player character"""
        return self.player

    def get_current_level(self) -> Level:
        """Return the current level"""
        return self.current_level

    def get_level_number(self) -> int:
        """Return current level number"""
        return self.level_number

    def get_stats(self) -> RunStats:
        """Return the live run statistics object"""
        return self.stats

    def is_game_over(self) -> bool:
        """Check if game is over (player dead or completed all levels)"""
        if not self.player.is_alive():
            return True
        if self.level_number > self.MAX_LEVELS:
            return True
        return not self.is_running

    def advance_to_next_level(self) -> Optional[Level]:
        """
        Generate and move player to the next dungeon level.

        Returns the new Level, or None if the game is already complete.
        The controller can use the returned level to update the camera.
        """
        if self.level_number >= self.MAX_LEVELS:
            self.end_game()
            return None

        self._update_adaptive_difficulty()
        self.level_number += 1
        self.stats.level_reached = self.level_number

        next_level = LevelGenerator(
            level_number=self.level_number,
            difficulty_bias=self.difficulty_bias,
        ).generate_level()
        self.current_level = next_level

        if next_level.start_room:
            center = next_level.start_room.get_center()
            self.player.set_position(center[0], center[1])

        self._mark_level_stats_baseline()

        return next_level

    def end_game(self) -> None:
        """Mark the game session as ended"""
        self.is_running = False

    def set_progress_metrics(
        self,
        difficulty_bias: int,
        level_attacks_start: int,
        level_hits_start: int,
        level_food_start: int,
        level_elixirs_start: int,
    ) -> None:
        self.difficulty_bias = max(-2, min(2, difficulty_bias))
        self._level_attacks_start = max(0, level_attacks_start)
        self._level_hits_start = max(0, level_hits_start)
        self._level_food_start = max(0, level_food_start)
        self._level_elixirs_start = max(0, level_elixirs_start)

    def _update_adaptive_difficulty(self) -> None:
        attacks = max(1, self.stats.attacks_made - self._level_attacks_start)
        hits = max(0, self.stats.hits_taken - self._level_hits_start)
        used_food = max(0, self.stats.food_eaten - self._level_food_start)
        used_elixirs = max(0, self.stats.elixirs_used - self._level_elixirs_start)
        resources_used = used_food + used_elixirs
        hp_ratio = self.player.get_health() / max(1, self.player.get_max_health())
        hit_ratio = hits / attacks

        change = 0
        if hp_ratio >= 0.7 and hit_ratio <= 0.25 and resources_used == 0:
            change = 1
        elif hp_ratio <= 0.35 or hit_ratio >= 0.6 or resources_used >= 2:
            change = -1

        self.difficulty_bias = max(-2, min(2, self.difficulty_bias + change))

    def _mark_level_stats_baseline(self) -> None:
        self._level_attacks_start = self.stats.attacks_made
        self._level_hits_start = self.stats.hits_taken
        self._level_food_start = self.stats.food_eaten
        self._level_elixirs_start = self.stats.elixirs_used