from unittest.mock import MagicMock

import pytest

from games.Force_Field.src.bot import Bot
from games.Force_Field.src.entity_manager import EntityManager
from games.Force_Field.src.map import Map
from games.Force_Field.src.player import Player
from games.Force_Field.src.sector import Sector, connected
from games.shared.map_base import MapBase


@pytest.mark.parametrize("size", [20, 30, 40, 50, 60])
def test_exhausted_generator_still_makes_a_connected_maze(monkeypatch, size):
    def sealed(arena):
        arena.grid = [[1] * size for _ in range(size)]
        arena.grid[5][5] = 0

    monkeypatch.setattr(MapBase, "create_map", sealed)
    arena = Map(size)
    assert arena._is_valid_map()
    cells = connected(arena, 1.5, 1.5)
    assert len(cells) == sum(row.count(0) for row in arena.grid)
    assert all(0 < x < size - 1 and 0 < y < size - 1 for x, y in cells)


def test_crowded_warp_uses_best_free_landing():
    game = MagicMock(
        player=Player(1.5, 1.5, 0), sector=Sector(), entity_manager=EntityManager()
    )
    game.game_map.size = 9
    game.game_map.is_wall.side_effect = lambda x, y: y != 1
    game.entity_manager.add_bot(Bot(5.5, 1.5, 1, "zombie"))
    game.entity_manager.add_bot(Bot(7.5, 1.5, 1, "zombie"))
    assert game.sector.warp(game)
    assert game.player.x in (4.5, 6.5)
    assert game.player.invincible


def test_no_safe_cell_does_not_spend_rift():
    game = MagicMock(player=Player(1.5, 1.5, 0), sector=Sector())
    game.game_map.size = 5
    game.game_map.is_wall.return_value = True
    assert not game.sector.warp(game)
    assert not game.sector.cooldown
    game.add_message.assert_called_once()
