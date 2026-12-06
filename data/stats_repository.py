"""Stats Repository - persistence for run statistics"""

import json
import os
from typing import List

from domain.entities.run_stats import RunStats


class StatsRepository:
    """
    Reads and writes the leaderboard to a JSON file.

    This is the only class in the project that touches the filesystem
    for statistics. All other code works with RunStats objects.

    The JSON file is a list of serialized RunStats dicts, one per run.
    New runs are appended — existing records are never overwritten,
    so multiple runs by the same nickname are stored separately.

    Usage:
        repo = StatsRepository()
        repo.save(run_stats)
        top10 = repo.load_all()   # sorted by treasure, descending
    """

    DEFAULT_PATH = os.path.join(
        os.path.dirname(__file__), "stats.json"
    )

    def __init__(self, path: str = DEFAULT_PATH) -> None:
        self._path = path

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def save(self, run: RunStats) -> None:
        """
        Append a finished run to the JSON file.

        Creates the file if it does not exist yet.
        """
        records = self._load_raw()
        records.append(run.to_dict())
        self._write_raw(records)

    def load_all(self, limit: int = 10) -> List[RunStats]:
        """
        Load all saved runs, sorted by treasure (descending).

        Args:
            limit: Maximum number of records to return (default 10).

        Returns:
            List of RunStats objects, best runs first.
        """
        raw     = self._load_raw()
        records = [RunStats.from_dict(d) for d in raw]
        records.sort(key=lambda r: r.treasure, reverse=True)
        return records[:limit]

    # ------------------------------------------------------------------ #
    #  Internal helpers                                                    #
    # ------------------------------------------------------------------ #

    def _load_raw(self) -> list:
        """Load raw list of dicts from JSON, or return [] on any error."""
        if not os.path.exists(self._path):
            return []
        try:
            with open(self._path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []

    def _write_raw(self, records: list) -> None:
        """Write raw list of dicts to JSON, creating dirs if needed."""
        os.makedirs(os.path.dirname(self._path), exist_ok=True)
        with open(self._path, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)
