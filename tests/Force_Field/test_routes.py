"""Blocked foes find dry flank routes and supplies share reachable spawn cells."""

import math
import random

import pytest

from games.Force_Field.src import foundry, sector, terrain
from games.Force_Field.src.bot import Bot
from games.Force_Field.src.entity_manager import EntityManager
from games.Force_Field.src.map import Map
from games.Force_Field.src.midway import MIDWAY
from games.Force_Field.src.player import Player
from games.Force_Field.src.spawn_manager import FFSpawnManager


def level() -> Map:
    arena = Map(20)
    for row in arena.grid[1:-1]:
        row[1:-1] = [0] * 18
    return arena


def test_actor_routes_around_a_u_and_does_not_clip() -> None:
    arena = level()
    for y in range(3, 13):
        arena.grid[y][9] = 1
    for x in range(4, 10):
        arena.grid[3][x] = arena.grid[12][x] = 1
    seeker = Bot(7.5, 7.5, 1, "zombie")
    player = Player(13.5, 7.5, 0)
    nearest = 20.0
    for _ in range(1500):
        seeker.update(arena, player, [])
        for i in (-0.15, 0.15):
            for j in (-0.15, 0.15):
                assert not arena.is_wall(seeker.x + i, seeker.y + j)
        nearest = min(nearest, math.hypot(player.x - seeker.x, player.y - seeker.y))
    assert nearest < 1.5


def test_barrier_removal_reopens_a_shortcut() -> None:
    from games.Force_Field.src.navigation import step

    arena = level()
    arena.grid[5][8] = 1
    way = step(arena, (7.72, 5.5), (10.5, 5.5))
    assert way and int(way[1]) != 5
    arena.grid[5][8] = 0
    assert step(arena, (7.72, 5.5), (10.5, 5.5)) == (8.5, 5.5)


@pytest.mark.parametrize("seed", range(10))
def test_loot_is_distinct_reachable_and_features_midway(seed: int) -> None:
    rng = random.getstate()
    try:
        random.seed(seed)
        arena = level()
        arena.terrain = terrain.Terrain(arena, seed + 1)
        foundry.build(arena)
        entities = EntityManager()
        spawn = (10.5, 4.5, 0.0)
        FFSpawnManager(entities).spawn_all(spawn, arena, seed + 1, "NORMAL")
        clear = sector.connected(arena, *spawn[:2])
        cells = [(int(b.x), int(b.y)) for b in entities.bots]
        assert all(pos in clear for pos in cells)
        assert len(set(cells)) == len(cells)
        assert any(b.enemy_type == "pickup_" + MIDWAY[seed % 6] for b in entities.bots)
    finally:
        random.setstate(rng)
