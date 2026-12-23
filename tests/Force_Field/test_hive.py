from unittest.mock import MagicMock

import pytest

from games.Force_Field.src.bot import Bot
from games.Force_Field.src.combat_system import CombatSystem
from games.Force_Field.src.entity_manager import EntityManager
from games.Force_Field.src.map import Map
from games.Force_Field.src.player import Player


@pytest.fixture
def hunt():
    arena = Map.__new__(Map)
    arena.size = 20
    arena.grid = [
        [int(x in (0, 19) or y in (0, 19)) for x in range(20)] for y in range(20)
    ]
    game = MagicMock(player=Player(2.5, 2.5, 0), game_map=arena, kills=0)
    game.entity_manager = EntityManager()
    game.combat_system = CombatSystem(game)
    game.player.switch_weapon("hive")
    assert game.player.current_weapon == "hive"
    return game


def fly(game, steps):
    actors = game.entity_manager
    for _ in range(steps):
        actors.update_projectiles(game.game_map, game.player, game)
        for shot in actors.projectiles:
            assert not game.game_map.is_wall(shot.x, shot.y)
    return actors.projectiles


def test_track_around_corner_and_retarget(hunt):
    first = Bot(6, 2.5, 1, "zombie")
    second = Bot(8, 4, 1, "demon")
    for y in range(1, 6):
        hunt.game_map.grid[y][5] = 1
    for enemy in (first, second):
        hunt.entity_manager.add_bot(enemy)
    hunt.combat_system.fire_weapon()
    assert fly(hunt, 5)[0].attached is first
    first.take_damage(9999)
    second.health = 500
    hp = second.health
    assert not fly(hunt, 110)
    assert second.health == hp - 28


@pytest.mark.parametrize("wall", [False, True])
def test_hive_releases_only_at_impact(hunt, wall):
    if wall:
        hunt.game_map.grid[2][5] = 1
    hunt.combat_system.fire_weapon(True)
    assert hunt.player.shield_active
    shots = fly(hunt, 2)
    assert len(shots) == 1 and shots[0].z > 0.5
    for _ in range(40):
        shots = fly(hunt, 1)
        if len(shots) > 1:
            break
    assert len(shots) == 9 and all(shot.weapon_type == "bee" for shot in shots)
    assert all(4 < shot.x < 5 if wall else shot.x > 7 for shot in shots)
    assert not fly(hunt, 200)


def test_swarm_stings_cluster_once_per_drone(hunt):
    bot = Bot(9.5, 3.5, 1, "demon")
    hunt.entity_manager.add_bot(bot)
    bot.health = 500
    hp = bot.health
    hunt.combat_system.fire_weapon(True)
    fly(hunt, 80)
    assert bot.health == hp - 9 * 28
    assert hunt.kills <= 1
