"""Relative threat bearings, channel separation and unobscured aim."""

import math
import os
import subprocess
import sys
from unittest.mock import Mock, patch

import pytest

from games.Force_Field.src.player import Player


def test_bearings_rotate_merge_and_expire_per_body() -> None:
    from games.Force_Field.src import impacts

    p = Player(4, 4, 0)
    impacts.strike(p, 12, 0)
    assert not p.directions
    p.invincible = False
    impacts.strike(p, 12, 0)
    impacts.strike(p, 3, math.tau - 0.08)
    assert len(p.directions) == 1 and p.health == 85
    assert not p.directions[0].blocked
    p.set_shield(True)
    impacts.strike(p, 44, math.pi)
    assert len(p.directions) == 2 and p.directions[-1].blocked
    assert p.health == 85
    for _ in range(55):
        p.update()
    assert not p.directions
    for i in range(10):
        impacts.strike(p, 1, i * 0.57)
    assert len(p.directions) == 4
    p.reset_respawn()
    assert not p.directions


def test_alert_pan_respects_turn_and_distance() -> None:
    from games.Force_Field.src.impacts import stereo
    from games.Force_Field.src.sound import SoundManager

    p = Player(4, 4, 0)
    a = stereo(p, 4, 8)
    assert 0 < a[0] < a[1] <= 1
    assert max(stereo(p, 4, 20)) < max(a)
    p.angle = math.pi
    assert stereo(p, 4, 8) == pytest.approx(a[::-1])
    p.angle = math.pi / 2
    left, right = stereo(p, 4, 8)
    assert left == pytest.approx(right)
    manager = SoundManager.__new__(SoundManager)
    manager.sound_enabled = True
    manager.sounds = {"windup": Mock()}
    with patch("games.Force_Field.src.sound.pg.mixer") as mixer:
        attack, voice = Mock(), Mock()
        mixer.Channel.side_effect = [attack, voice].__getitem__
        manager.alert("windup", a)
        attack.set_volume.assert_called_with(*a)
        voice.stop.assert_called_once()
        manager.play_sound("windup")
        attack.set_volume.assert_called_with(1.0, 1.0)


def test_damage_direction_never_covers_the_sights() -> None:
    script = """
import pygame as pg, numpy as np, math
from games.Force_Field.src import impacts
from games.Force_Field.src.player import Player
pg.init()
screen=pg.display.set_mode((1280,720))
p=Player(5,5,0)
p.invincible=False
impacts.strike(p,10,math.pi/2)
for angle in (0,math.pi):
    screen.fill(0)
    p.angle=angle
    impacts.draw(screen,p)
    rgb=pg.surfarray.array3d(screen)
    assert not np.any(rgb[595:685,315:405])
    assert rgb[0:20].any()
    assert np.any(rgb[685:860,300:420]) == (angle==0)
    assert np.any(rgb[410:595,300:420]) == (angle!=0)
    assert not screen.get_locked()
pg.quit()
"""
    subprocess.run(
        [sys.executable, "-c", script],
        check=True,
        timeout=30,
        env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"),
    )
