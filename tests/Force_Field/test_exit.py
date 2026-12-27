"""Exit collision and route cues must agree with physical access to the portal."""

from types import SimpleNamespace
from unittest.mock import MagicMock

from games.Force_Field.src import foundry, gameplay_runtime, terrain
from games.Force_Field.src.map import Map
from games.Force_Field.src.player import Player


def _exit() -> SimpleNamespace:
    arena = Map(20)
    for line in arena.grid[1:-1]:
        line[1:-1] = [0] * 18
    arena.grid[3][3] = 1
    return SimpleNamespace(
        player=Player(2.75, 3.5, 0),
        game_map=arena,
        portal={"x": 4.2, "y": 3.5},
        level_times=[],
        level_start_time=0,
        total_paused_time=0,
        entity_manager=MagicMock(),
        sound_manager=MagicMock(),
    )


def test_nearby_exit_requires_an_open_path() -> None:
    game = _exit()
    assert not gameplay_runtime.check_portal_completion(game)
    assert not game.level_times
    game.game_map.grid[3][3] = 0
    assert gameplay_runtime.check_portal_completion(game)
    assert len(game.level_times) == 1


def test_route_bends_around_walls_and_avoids_water() -> None:
    from games.Force_Field.src import exits

    game = _exit()
    game.portal = {"x": 6.5, "y": 3.5}
    chain = exits.path(game)
    assert len(chain) == 7
    assert (3.5, 3.5) not in chain
    assert chain[-1] == (6.5, 3.5)
    arena = game.game_map
    arena.terrain = terrain.Terrain(arena, 1)
    foundry.build(arena)
    game.player.x, game.player.y = 10.5, 10.5
    game.portal = {"x": 13.5, "y": 10.5}
    exits.settle(game)
    x, y = game.portal["x"], game.portal["y"]
    assert not arena.terrain.unsafe(x, y)
    assert not arena.is_wall(x, y)
    assert all(not arena.terrain.unsafe(*v) for v in exits.path(game))
    game.player.upper = True
    assert not exits.path(game)


def test_gate_insets_the_rim_from_a_nearby_wall() -> None:
    from games.Force_Field.src import exits

    game = _exit()
    exits.settle(game)
    assert 4.39 <= game.portal["x"] <= 4.61
    assert game.portal["y"] == 3.5
