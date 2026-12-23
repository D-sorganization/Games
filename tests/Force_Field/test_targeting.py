from types import SimpleNamespace

import pytest

from games.Force_Field.src.bot import Bot
from games.Force_Field.src.entity_manager import EntityManager
from games.Force_Field.src.map import Map
from games.Force_Field.src.player import Player
from games.Force_Field.src.targeting import acquire


def test_assist_respects_cover_and_override():
    arena = Map.__new__(Map)
    arena.size = 24
    arena.grid = [[0] * 24 for _ in range(24)]
    game = SimpleNamespace(
        game_map=arena,
        player=Player(3.5, 3.5, 0),
        entity_manager=EntityManager(),
        aim_assist=True,
    )
    enemy = Bot(8.5, 4, 1, "zombie")
    game.entity_manager.add_bot(enemy)
    game.entity_manager.add_bot(Bot(2, 3.5, 1, "zombie"))
    game.entity_manager.add_bot(Bot(4, 3.5, 1, "health_pack"))
    assert acquire(game) is enemy
    from games.Force_Field.src.targeting import align

    align(game)
    assert 0.09 < game.player.angle < 0.11
    game.player.angle = 0
    arena.grid[3][5] = 1
    assert acquire(game) is None
    arena.grid[3][5] = 0
    game.aim_assist = False
    assert acquire(game) is None
    assert game.player.angle == pytest.approx(0)
