from types import SimpleNamespace
from unittest.mock import MagicMock

import pygame
import pytest

from games.Force_Field.src.input_manager import InputManager
from games.Force_Field.src.player import Player


@pytest.mark.parametrize("action", ["move", "strafe"])
def test_leave_overlapping_mob_but_respect_walls(action):
    p = Player(2, 2, 0)
    arena = MagicMock()
    arena.is_wall.return_value = False
    enemies = [SimpleNamespace(x=2, y=2, alive=True, enemy_type="zombie")]
    getattr(p, action)(arena, enemies)
    assert p.x + p.y > 4
    old = p.x, p.y
    p.dash()
    arena.is_wall.return_value = True
    getattr(p, action)(arena, enemies)
    assert (p.x, p.y) == old


def test_dash_through_mob_and_ignore_pickups():
    arena = MagicMock()
    arena.is_wall.return_value = False
    p = Player(2, 2, 0)
    bot = SimpleNamespace(x=2.6, y=2, alive=True, enemy_type="zombie")
    p.move(arena, [bot])
    assert p.x == 2
    p.dash()
    p.move(arena, [bot])
    assert p.x > 2
    p = Player(2, 2, 0)
    bot.enemy_type = "health_pack"
    p.move(arena, [bot])
    assert p.x > 2


def test_unique_defaults_and_secondary():
    keys = InputManager.DEFAULT_BINDINGS
    assert len(set(keys.values())) == len(keys)
    assert keys["shoot_alt"] == pygame.K_LALT
    assert keys["next_weapon"] == pygame.K_TAB
