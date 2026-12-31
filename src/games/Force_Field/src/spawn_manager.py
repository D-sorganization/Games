"""Force Field-specific spawn manager."""

from __future__ import annotations

import random
from typing import Any

from games.shared.spawn_manager import SpawnManagerBase

from . import constants as C  # noqa: N812
from .bot import Bot
from .midway import MIDWAY
from .sector import connected


class FFSpawnManager(SpawnManagerBase):
    """Spawn manager configured for Force Field."""

    SPAWN_EXCLUSIONS = [
        "boss",
        "demon",
        "ball",
        "beast",
        "health_pack",
        "ammo_box",
        "bomb_item",
        "pickup_rocket",
        "pickup_flamethrower",
        "pickup_pulse",
        "pickup_freezer",
    ]

    BOSS_OPTIONS = ["ball", "beast"]
    WEAPON_PICKUPS = [
        "pickup_rifle",
        "pickup_shotgun",
        "pickup_plasma",
        "pickup_minigun",
        "pickup_flamethrower",
        "pickup_pulse",
        "pickup_freezer",
    ]

    def __init__(self, entity_manager: Any) -> None:
        super().__init__(entity_manager, C)

    def _make_bot(
        self,
        x: float,
        y: float,
        level: int,
        enemy_type: str,
        difficulty: str = "NORMAL",
    ) -> Bot:
        return Bot(x, y, level, enemy_type, difficulty=difficulty)

    def spawn_all(
        self,
        player_pos: tuple[float, float, float],
        game_map: Any,
        level: int,
        difficulty: str,
    ) -> None:
        """Sample distinct open cells, relaxing the safe zone only when necessary."""
        if level < 1 or difficulty not in self.C.DIFFICULTIES:
            raise ValueError("Invalid campaign settings")
        px, py, _ = player_pos
        reachable = (
            connected(game_map, px, py) if not game_map.is_wall(px, py) else None
        )
        cells = []
        for y in range(1, game_map.size - 1):
            for x in range(1, game_map.size - 1):
                distance = (x + 0.5 - px) ** 2 + (y + 0.5 - py) ** 2
                if reachable and (x, y) not in reachable:
                    continue
                if distance >= 4 and not game_map.is_wall(x, y):
                    cells.append((distance, x + 0.5, y + 0.5))
        random.shuffle(cells)
        # Stable sorting keeps all equally safe choices randomized.
        cells.sort(
            key=lambda pos: min(pos[0], C.SPAWN_SAFE_ZONE_RADIUS**2), reverse=True
        )
        count = self._get_num_enemies(level, difficulty)
        for index, (_, spawn_x, spawn_y) in enumerate(cells[: count + 1]):
            kind = (
                random.choice(self.BOSS_OPTIONS)
                if index == 0
                else self._get_enemy_type()
            )
            if index in (1, 2):
                kind = ("shardback", "manta")[(index + level) % 2]
            self.entity_manager.add_bot(
                self._make_bot(spawn_x, spawn_y, level, kind, difficulty)
            )
        free = cells[count + 1 :]
        random.shuffle(free)
        pickups = ["pickup_" + MIDWAY[(level - 1) % len(MIDWAY)]]
        pickups.extend(
            name for name in self.WEAPON_PICKUPS if random.random() < self.PICKUP_CHANCE
        )
        for _ in range(self.ITEM_COUNT):
            roll = random.random()
            if roll < 0.2:
                pickups.append("health_pack")
            else:
                pickups.append("ammo_box" if roll < 0.7 else "bomb_item")
        for name, (_, px, py) in zip(pickups, free, strict=False):
            self.entity_manager.add_bot(self._make_bot(px, py, level, name))
