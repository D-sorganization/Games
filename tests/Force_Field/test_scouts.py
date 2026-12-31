import math
from types import SimpleNamespace

import pytest

from games.Force_Field.src.bot import Bot
from games.Force_Field.src.entity_manager import EntityManager
from games.Force_Field.src.map import Map
from games.Force_Field.src.player import Player
from games.Force_Field.src.sector import Sector


@pytest.fixture
def game():
    m = Map.__new__(Map)
    m.size = 20
    m.grid = [[int(x in (0, 19) or y in (0, 19)) for x in range(20)] for y in range(20)]
    sector = Sector()
    sector.scouts.random.seed(19)
    return SimpleNamespace(
        player=Player(5.5, 5.5, 0),
        hero="Dieter",
        sector=sector,
        game_map=m,
        entity_manager=EntityManager(),
    )


def test_only_dieter_gets_helpers(game):
    game.hero = "Claire"
    game.sector.tick(game)
    assert not game.sector.scouts.cats
    game.hero = "Dieter"
    for _ in range(60):
        game.sector.tick(game)
    cats = game.sector.scouts.cats
    assert [c.name for c in cats] == ["Pixel", "Jarvis", "Friday"]
    assert len({int(c.y) for c in cats}) == 3
    assert not game.entity_manager.bots
    assert any(c.x < game.player.x for c in cats)


def test_walls_and_warps(game):
    for row in game.game_map.grid:
        row[7] = 1
    for _ in range(120):
        game.sector.tick(game)
        assert all(c.x < 7 for c in game.sector.scouts.cats)
    game.player.x = 15
    game.sector.tick(game)
    assert all(math.hypot(c.x - 15, c.y - 5.5) < 1 for c in game.sector.scouts.cats)


def test_cats_warn_and_stagger_visible_enemy_only(game):
    first = Bot(8, 5.5, 1, "zombie")
    blocked = Bot(5.5, 8, 1, "zombie")
    game.game_map.grid[7][5] = 1
    for target in (first, blocked):
        game.entity_manager.add_bot(target)
    game.sector.tick(game)
    game.sector.scouts.cats[0].x = 7
    game.sector.scouts.cats[0].y = 5.5
    game.sector.scouts.scan(game)
    assert first in game.sector.scouts.marked
    assert first.gust > 0
    assert blocked not in game.sector.scouts.marked
    assert blocked.gust == 0
    assert first.scent == 360 and blocked.scent == 0


def test_cats_explore_off_camera(game):
    for _ in range(240):
        game.sector.tick(game)
    cats = game.sector.scouts.cats
    assert max(math.dist((c.x, c.y), (5.5, 5.5)) for c in cats) > 3.6
    assert any(c.x < 5.5 for c in cats)


def test_every_weapon_has_a_model():
    from games.Force_Field.src.armory import MOUNTS
    from games.Force_Field.src.constants import WEAPONS

    assert set(MOUNTS) == set(WEAPONS)
    assert len(set(MOUNTS.values())) == len(WEAPONS)


def test_prowl_accelerates_turns_then_stops(game):
    from games.Force_Field.src.scouts import Scout

    cat = Scout("Friday", 5.5, 5.5)
    cat.prowl(game.game_map, (9, 5.5))
    initial = cat.velocity
    cat.prowl(game.game_map, (9, 5.5))
    assert 0 < initial < cat.velocity < 0.15
    cat.prowl(game.game_map, (6, 9))
    assert 0 < cat.angle < math.pi / 4
    for _ in range(120):
        cat.prowl(game.game_map, (6, 9))
    assert not cat.moving and math.dist((cat.x, cat.y), (6, 9)) < 0.3
