import pytest

from games.Force_Field.src.constants import WEAPONS
from games.Force_Field.src.motion import recoil


@pytest.mark.parametrize("weapon", WEAPONS)
def test_recoil_settles(weapon):
    duration = WEAPONS[weapon]["cooldown"]
    assert recoil(weapon, 0) == 0
    assert recoil(weapon, duration) > 0


def test_heavy_kick():
    assert recoil("rocket", WEAPONS["rocket"]["cooldown"]) > recoil(
        "pistol", WEAPONS["pistol"]["cooldown"]
    )


@pytest.mark.parametrize("muzzle", [(680, 440), (640, 438)])
def test_beam_follows_current_mount(muzzle):
    from types import SimpleNamespace
    from unittest.mock import Mock, patch

    import pygame as pg

    from games.Force_Field.src.motion import discharge
    from games.Force_Field.src.particle_system import ParticleSystem
    from games.Force_Field.src.player import Player

    screen = pg.Surface((1280, 720))
    particles = ParticleSystem()
    particles.add_laser((1080, 540), (640, 360), (255, 0, 0), 5, 3)
    player = Player(2, 2, 0)
    player.current_weapon = "laser"
    game = SimpleNamespace(screen=screen, particle_system=particles, player=player)
    with patch.object(pg, "draw", Mock()) as draw:
        discharge(game, *muzzle, 1)
    draw.line.assert_called_once_with(screen, (255, 0, 0), muzzle, (640, 360), 5)
    draw.aaline.assert_called_once_with(screen, "white", muzzle, (640, 360))


def test_switch_cancels_previous_kick():
    from games.Force_Field.src.motion import kick
    from games.Force_Field.src.player import Player

    player = Player(2, 2, 0)
    player.current_weapon = player.last_fired = "rocket"
    player.shoot_timer = WEAPONS["rocket"]["cooldown"]
    assert kick(player) > 0
    player.current_weapon = "rifle"
    assert kick(player) == 0
