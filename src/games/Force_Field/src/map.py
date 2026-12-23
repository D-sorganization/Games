"""Map for Force Field game with quality validation."""

from __future__ import annotations

from games.shared.map_base import MapBase

from .constants import DEFAULT_MAP_SIZE
from .terrain import Terrain


class Map(MapBase):
    """Game map with walls and buildings, validates map quality."""

    def __init__(self, size: int = DEFAULT_MAP_SIZE):
        """Initialize a map with walls and buildings.

        Args:
            size: Map size (default: DEFAULT_MAP_SIZE)
        """
        super().__init__(size, generate=False)
        self.terrain: Terrain | None = None
        self.ceilings: dict[tuple[int, int], float] = {}
        self._create_validated_map()

    def headroom(self, x: float, y: float) -> float:
        """World units above the floor. Unroofed cells have unlimited clearance."""
        return min(
            self.ceilings.get((int(x + i), int(y + j)), float("inf"))
            for i in (-0.16, 0.16)
            for j in (-0.16, 0.16)
        )

    def _create_validated_map(self) -> None:
        """Create map with quality validation (retry up to 20 times)."""
        for _ in range(20):
            # Use parent's create_map logic
            super().create_map()

            # Validate map quality
            if self._is_valid_map():
                return
        # Keep connected loops around islands of cover if the generator stalls.
        last = self.size - 1
        for y, row in enumerate(self.grid):
            for x in range(self.size):
                edge = x in (0, last) or y in (0, last)
                cover = (
                    2 < x < last - 2
                    and 2 < y < last - 2
                    and x % 6 in (3, 4, 5)
                    and y % 6 in (3, 4, 5)
                )
                row[x] = 1 if edge else 2 if cover else 0

    def _is_valid_map(self) -> bool:
        """Check if map meets quality criteria (15% walkable area)."""
        size = self.size
        min_walkable = int(size * size * 0.15)

        # Count walkable tiles
        walkable_count = sum(
            1 for i in range(size) for j in range(size) if self.grid[i][j] == 0
        )

        return walkable_count >= min_walkable
