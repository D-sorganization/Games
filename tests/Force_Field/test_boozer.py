from unittest.mock import MagicMock

import pytest

from games.Force_Field.src.bot import Bot
from games.Force_Field.src.combat_system import CombatSystem
from games.Force_Field.src.entity_manager import EntityManager
from games.Force_Field.src.player import Player


@pytest.fixture
def mission():
    game = MagicMock(player=Player(2, 2, 0), kills=0)
    game.game_map.width = game.game_map.height = 30
    game.game_map.grid = [[0] * 30 for _ in range(30)]
    game.game_map.is_wall.return_value = False
    game.entity_manager = EntityManager()
    game.combat_system = CombatSystem(game)
    game.player.invincible = False
    return game


def test_cloud_damages_in_range_and_clears(mission):
    game = mission
    game.player.switch_weapon("boozer")
    game.combat_system.fire_weapon()
    for _ in range(65):
        game.combat_system.gas.tick(game)
    assert 85 < game.player.health < 100
    assert game.combat_system.gas.dizzy
    game.sound_manager.play_sound.assert_any_call("cough")
    game.player.x = 22
    hp = game.player.health
    for _ in range(500):
        game.combat_system.gas.tick(game)
    assert game.player.health == hp
    assert not game.combat_system.gas.clouds and not game.combat_system.gas.dizzy


@pytest.mark.parametrize("name", ["boozer", "c4"])
def test_arm_field_before_blast(mission, name):
    g = mission
    g.player.switch_weapon(name)
    bot = Bot(3, 2, 1, "zombie")
    g.entity_manager.add_bot(bot)
    g.combat_system.fire_weapon()
    g.combat_system.fire_weapon(True)
    assert g.player.shield_active
    g.player.set_shield(False)
    assert g.player.shield_active and not bot.alive and g.player.health == 100
    assert not g.combat_system.gas.clouds


def test_empty_field_prevents_unprotected_ignition(mission):
    g = mission
    g.player.switch_weapon("boozer")
    g.combat_system.fire_weapon()
    g.player.shield_timer = 0
    g.combat_system.fire_weapon(True)
    assert g.combat_system.gas.clouds and not g.player.shield_active


def test_empty_detonator_uses_no_field_energy(mission):
    mission.player.switch_weapon("c4")
    mission.combat_system.fire_weapon(True)
    assert not mission.player.shield_active
