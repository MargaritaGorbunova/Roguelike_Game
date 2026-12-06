"""RunStats entity - statistics for a single game run"""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class RunStats:
    """
    Tracks all statistics for a single game run.

    Created when a new game starts, updated throughout the run,
    and saved to the leaderboard when the run ends (win or loss).

    Attributes:
        nickname:         Player-entered name shown in the leaderboard.
        level_reached:    Deepest dungeon level the player reached.
        treasure:         Total gold collected (copied from backpack on save).
        enemies_killed:   Number of enemies defeated.
        food_eaten:       Number of food items consumed.
        elixirs_used:     Number of elixirs drunk.
        scrolls_read:     Number of scrolls read.
        attacks_made:     Number of attacks initiated by the player.
        hits_taken:       Number of times the player was successfully hit.
        start_time:       Timestamp when the run began (set automatically).
        duration_seconds: Total run duration in seconds (set on run end).
        victory:          True if the player completed all 21 levels.
    """

    nickname:         str   = "Anonymous"
    level_reached:    int   = 1
    treasure:         int   = 0
    enemies_killed:   int   = 0
    food_eaten:       int   = 0
    elixirs_used:     int   = 0
    scrolls_read:     int   = 0
    attacks_made:     int   = 0
    hits_taken:       int   = 0
    duration_seconds: float = 0.0
    victory:          bool  = False

    # Not stored in JSON — used only during an active run
    start_time: datetime = field(default_factory=datetime.now, compare=False)

    # ------------------------------------------------------------------ #
    #  Convenience                                                         #
    # ------------------------------------------------------------------ #

    def finish(self, victory: bool, treasure: int) -> None:
        """
        Finalise the run: record duration, victory flag, and final treasure.

        Call this once when the game ends (player died or completed level 21).
        """
        self.victory          = victory
        self.treasure         = treasure
        self.duration_seconds = (datetime.now() - self.start_time).total_seconds()

    def get_current_duration(self) -> float:
        """
        Return elapsed seconds since the run started.

        Unlike duration_seconds (which is only set on finish()),
        this can be called at any point during an active run.
        """
        return (datetime.now() - self.start_time).total_seconds()

    def format_duration(self) -> str:
        """Return the final recorded duration as mm:ss string."""
        total = int(self.duration_seconds)
        return f"{total // 60:02d}:{total % 60:02d}"

    def format_current_duration(self) -> str:
        """Return the live elapsed time as mm:ss string."""
        total = int(self.get_current_duration())
        return f"{total // 60:02d}:{total % 60:02d}"

    def to_dict(self) -> dict:
        """Serialize to a plain dict for JSON storage."""
        return {
            "nickname":         self.nickname,
            "level_reached":    self.level_reached,
            "treasure":         self.treasure,
            "enemies_killed":   self.enemies_killed,
            "food_eaten":       self.food_eaten,
            "elixirs_used":     self.elixirs_used,
            "scrolls_read":     self.scrolls_read,
            "attacks_made":     self.attacks_made,
            "hits_taken":       self.hits_taken,
            "duration_seconds": self.duration_seconds,
            "victory":          self.victory,
        }

    @staticmethod
    def from_dict(data: dict) -> "RunStats":
        """Deserialize from a plain dict loaded from JSON."""
        stats = RunStats(
            nickname         = data.get("nickname",         "Anonymous"),
            level_reached    = data.get("level_reached",    1),
            treasure         = data.get("treasure",         0),
            enemies_killed   = data.get("enemies_killed",   0),
            food_eaten       = data.get("food_eaten",       0),
            elixirs_used     = data.get("elixirs_used",     0),
            scrolls_read     = data.get("scrolls_read",     0),
            attacks_made     = data.get("attacks_made",     0),
            hits_taken       = data.get("hits_taken",       0),
            duration_seconds = data.get("duration_seconds", 0.0),
            victory          = data.get("victory",          False),
        )
        return stats