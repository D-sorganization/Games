from unittest.mock import MagicMock

import pygame

from games.Force_Field.src.entity_manager import EntityManager
from games.Force_Field.src.input_manager import InputManager
from games.Force_Field.src.player import Player
from games.Force_Field.src.projectile import Projectile


def test_takeoff_apex_and_landing():
    p = Player(1, 1, 0)
    assert p.jump()
    assert not p.jump()
    for _ in range(17):
        p.update()
    assert p.elevation > 0.5
    for _ in range(35):
        p.update()
    assert p.elevation == 0 and p.jump()
    p.reset_respawn()
    assert p.elevation == p.vertical_speed == 0


def test_duck_and_leap_dodge_different_bolts():
    p = Player(1, 1, 0)
    p.invincible = False

    def hit(z):
        shot = Projectile(1, 1, 0, 12, 0.2, z=z)
        EntityManager()._handle_enemy_projectile(shot, p, MagicMock())
        return not shot.alive

    assert hit(0.5)
    p.duck(True)
    for _ in range(6):
        p.update()
    assert not hit(0.5) and hit(0.2)
    assert p.jump()
    for _ in range(16):
        p.update()
    assert not hit(0.2) and hit(0.95)


def test_default_actions():
    keys = InputManager.DEFAULT_BINDINGS
    assert keys["jump"] == pygame.K_SPACE and keys["crouch"] == pygame.K_LCTRL
    assert keys["shield"] == pygame.K_x
    assert len(set(keys.values())) == len(keys)
