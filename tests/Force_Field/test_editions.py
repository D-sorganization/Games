"""Drive the title and both illustrated renderers with real SDL."""

import os
import subprocess
import sys


def test_terrain_classic() -> None:
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    subprocess.run([sys.executable, "-c", PLAY], env=env, check=True, timeout=60)


PLAY = """
from unittest.mock import patch

import pygame as pg
from games.Force_Field.src import breach_ui, camera, models, world
from games.Force_Field.src.edition import Edition
from games.Force_Field.src.game import Game
from games.Force_Field.src.game_loop import run_frame
from games.shared.constants import GameState
from games.shared.sound_manager_base import NullSoundManager

pg.init()
g = Game(NullSoundManager())
g.state = GameState.MENU

def send(event, **attrs):
    pg.event.post(pg.event.Event(event, **attrs))
    run_frame(g)

def key(code):
    send(pg.KEYDOWN, key=code)

def click(rect):
    send(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center)

def play():
    assert g.state == GameState.MAP_SELECT
    key(pg.K_RETURN)
    assert g.state == GameState.PLAYING
    g.third_person = False
    with patch.object(breach_ui, "viewmodel", wraps=breach_ui.viewmodel) as first:
        run_frame(g)
        first.assert_called_once()
    with patch.object(camera, "draw", wraps=camera.draw) as third:
        g.third_person = True
        run_frame(g)
        third.assert_called_once()
    assert g.raycaster.land is g.game_map.terrain
    g.state = GameState.MENU

assert g.edition is Edition.BREACH
key(pg.K_UP)
assert g.edition is Edition.TERRAIN and g.enhanced
with patch.object(world, "device", side_effect=AssertionError("CPU path requested GL")):
    key(pg.K_RETURN)
    play()
    assert g.game_map.terrain.pits.any() and not g.game_map.terrain.site
    assert g.raycaster.world is None

send(pg.JOYHATMOTION, value=(1,0))
assert g.gpu_scenery
click(breach_ui.scenery_button())
assert not g.gpu_scenery and g.state == GameState.MENU
key(pg.K_LEFT)
click(breach_ui.button(2))
with patch.object(models, "Cast", side_effect=AssertionError("mesh pass")):
    play()
    if world.device():
        assert g.raycaster.world and g.raycaster.world.actors is None
        assert g.game_map.terrain.site
    else:
        assert g.raycaster.world is None and not g.game_map.terrain.site
key(pg.K_TAB)
assert g.edition is Edition.BREACH
key(pg.K_DOWN)
assert not g.enhanced
key(pg.K_RETURN)
play()
assert g.raycaster.world is None and g.game_map.terrain is None
pg.quit()
"""
