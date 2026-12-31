"""Continuous collision checks between consecutive sub-tile samples."""

import math
from types import SimpleNamespace

import pytest

from games.Force_Field.src import camera, foundry
from games.Force_Field.src.map import Map
from games.Force_Field.src.player import Player
from games.Force_Field.src.terrain import Terrain


@pytest.fixture
def arena() -> Map:
    """Keep the perimeter, clearing the interior for precise corner tests."""
    level = Map(40)
    for row in level.grid[1:-1]:
        row[1:-1] = [0] * 38
    return level


def test_knockback_sweeps_the_whole_footprint(arena: Map) -> None:
    """A gust can cross a wall corner with both endpoint boxes in open space."""
    from games.Force_Field.src.solids import mobile, walkable

    arena.grid[6][6] = 1
    start, end = (5.83, 6.1), (6.1, 5.83)
    assert mobile(arena, *start) and mobile(arena, *end)
    assert not walkable(arena, *start, *end)
    assert not walkable(arena, *end, *start)
    assert walkable(arena, 5.61, 6.03, 6.03, 5.61)


def test_diagonal_dash_glances_off_outer_corner(arena: Map) -> None:
    """Leave the sliding axis available even on a sub-tile diagonal."""
    arena.grid[6][6] = 1
    player = Player(6.1, 5.83, math.pi * 0.75)
    player.move(arena, [], speed=0.27 * math.sqrt(2))
    assert player.x == pytest.approx(5.83)
    assert player.y == pytest.approx(5.83)


def test_boom_cannot_graze_between_two_samples(arena: Map) -> None:
    arena.grid[6][6] = 1
    player = Player(5.78, 5.954, math.pi * 0.75 + math.atan(0.22))
    game = SimpleNamespace(player=player, third_person=True, game_map=arena)
    eye = camera.perspective(game).player
    assert player.x < eye.x < 5.86


def test_upper_deck_posts_block_a_diagonal_sweep(arena: Map) -> None:
    arena.terrain = Terrain(arena, 3)
    foundry.build(arena)
    player = Player(13.23, 20.21, math.pi * 0.75)
    player.upper = True
    player.move(arena, [], speed=0.28 * math.sqrt(2))
    assert player.x > 13.21
    assert player.upper


def test_sweeps_against_expanded_box_reference(arena: Map) -> None:
    """Test all four approaches with clear endpoints on either side of a corner."""
    from games.Force_Field.src.solids import BODY_RADIUS, Box, mobile, walkable

    arena.grid[6][6] = 1
    tile = Box((6.0, 6.0, 0.0), (1.0, 1.0, 1.0))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x = 6.5 + sx * (0.5 + BODY_RADIUS)
            y = 6.5 + sy * (0.5 + BODY_RADIUS)
            for i in (0.01, 0.08, 0.22):
                for j in (0.02, 0.10, 0.23):
                    a = (x + sx * i, y - sy * 0.08)
                    b = (x - sx * 0.12, y + sy * j)
                    assert mobile(arena, *a) and mobile(arena, *b)
                    blocked = tile.intersects((*a, 0.5), (*b, 0.5), BODY_RADIUS)
                    assert walkable(arena, *a, *b) != blocked, (a, b, blocked)


def test_boom_sweeps_around_ridge(arena: Map) -> None:
    land = arena.terrain = Terrain(arena, 1)
    land.z.fill(0)
    land.z[6, 6] = 1.5
    p = Player(5.78, 5.954, math.pi * 0.75 + math.atan(0.22))
    eye = camera.perspective(
        SimpleNamespace(player=p, third_person=True, game_map=arena)
    ).player
    assert p.x < eye.x < 5.86


def test_enemy_knockback_cannot_skip_past_column(arena: Map) -> None:
    from games.Force_Field.src.solids import mobile, walkable

    arena.terrain = Terrain(arena, 3)
    foundry.build(arena)
    a, b = (12.65, 20.17), (12.915, 20.46)
    assert mobile(arena, *a) and mobile(arena, *b)
    assert not walkable(arena, *a, *b)
    assert walkable(arena, 12.57, 20.39, 12.80, 20.56)


@pytest.mark.parametrize("hazard", ["pit", "cliff"])
def test_diagonal_terrain_between_dry_landings(arena: Map, hazard: str) -> None:
    from games.Force_Field.src.solids import walkable

    land = arena.terrain = Terrain(arena, 3)
    foundry.build(arena)
    land.z[5:8, 5:8] = 0.2
    if hazard == "pit":
        land.pits[6, 6] = True
    else:
        land.z[6, 6] = 1.05
    assert not walkable(arena, 5.97, 6.2, 6.2, 5.97)
    assert walkable(arena, 5.8, 6.01, 6.01, 5.8)


def test_grounded_player_stops_at_diagonal_ridge(arena: Map) -> None:
    land = arena.terrain = Terrain(arena, 2)
    foundry.build(arena)
    land.z[5:8, 5:8] = 0.1
    land.z[6, 6] = 0.9
    p = Player(5.97, 6.2, -math.pi * 0.25)
    p.move(arena, [], speed=0.23 * math.sqrt(2))
    assert p.x < 6
    p.elevation = 1
    p.move(arena, [], speed=0.23 * math.sqrt(2))
    assert p.x > 6
