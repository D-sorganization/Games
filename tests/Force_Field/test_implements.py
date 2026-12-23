from unittest.mock import MagicMock

import pytest

from games.Force_Field.src.bot import Bot
from games.Force_Field.src.combat_system import CombatSystem
from games.Force_Field.src.entity_manager import EntityManager
from games.Force_Field.src.player import Player


@pytest.fixture
def fight():
    game = MagicMock()
    game.player = Player(1, 1, 0)
    game.game_map.is_wall.return_value = False
    game.game_map.get_wall_type.return_value = 0
    game.game_map.width = game.game_map.height = 20
    game.game_map.grid = [[0] * 20 for _ in range(20)]
    game.kills = 0
    game.entity_manager = EntityManager()
    game.combat_system = CombatSystem(game)
    game.projectiles = game.entity_manager.projectiles
    bot = Bot(2, 1, 1, "zombie")
    bot.health = 250
    game.entity_manager.add_bot(bot)
    game.entity_manager._update_spatial_grid()
    return game, bot


def tick(g):
    g.entity_manager.update_projectiles(g.game_map, g.player, g)


def test_coat_root_ignite(fight):
    game, bot = fight
    game.player.switch_weapon("slimer")
    game.combat_system.fire_weapon()
    tick(game)
    assert bot.gel > 0
    bot.update(game.game_map, game.player, [])
    assert (bot.x, bot.y) == (2, 1)
    bot.take_damage(3)
    assert not bot.gel and bot.burning > 0 and bot.health < 200


def test_secondary_torch(fight):
    g, b = fight
    g.player.switch_weapon("slimer")
    g.combat_system.fire_weapon(True)
    assert g.projectiles and all(p.weapon_type == "flamethrower" for p in g.projectiles)


def test_charge_sticks_follows_and_detonates_once(fight):
    g, b = fight
    g.player.switch_weapon("c4")
    g.combat_system.fire_weapon()
    tick(g)
    b.x += 2
    tick(g)
    assert g.entity_manager.projectiles[0].x == b.x and b.health == 250
    g.combat_system.fire_weapon(True)
    tick(g)
    g.combat_system.fire_weapon(True)
    assert not b.alive and not g.entity_manager.projectiles and g.kills == 1


def test_blower_carries_enemy_until_wall(fight):
    g, b = fight
    g.player.switch_weapon("blower")
    g.combat_system.fire_weapon()
    g.game_map.is_wall.side_effect = lambda x, y: x >= 6
    for _ in range(14):
        b.update(g.game_map, g.player, [])
    assert 5 < b.x < 6 and 150 < b.health < 250


def test_pole_saw_respects_range(fight):
    g, b = fight
    g.player.switch_weapon("polesaw")
    b.x = 10
    g.combat_system.fire_weapon()
    assert b.health == 250
    b.x = 3
    g.combat_system.fire_weapon()
    assert b.health < 250


def test_detonating_in_flight_never_rearms(fight):
    g, _ = fight
    g.player.switch_weapon("c4")
    g.combat_system.fire_weapon()
    g.combat_system.fire_weapon(True)
    tick(g)
    assert not g.entity_manager.projectiles
