import os
import subprocess
import sys


def test_raw_capture_and_navigation(tmp_path):
    subprocess.run(
        [sys.executable, "-c", PLAY],
        cwd=tmp_path,
        timeout=45,
        check=True,
        env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"),
    )


PLAY = """
import pygame as pg
from games.Force_Field.src.game import Game
from games.Force_Field.src.game_loop import run_frame
from games.shared.constants import GameState
from games.shared.sound_manager_base import NullSoundManager
pg.init()
g=Game(NullSoundManager())
g.state=GameState.MAP_SELECT
def press(k,pad=False):
    event=pg.event.Event
    pg.event.post(event(pg.JOYBUTTONDOWN,button=k) if pad else event(pg.KEYDOWN,key=k))
    run_frame(g)
press(pg.K_F2)
assert g.state==GameState.KEY_CONFIG
press(pg.K_SPACE)
assert g.binding_action=="move_forward"
press(pg.K_y)
assert g.input_manager.bindings["move_forward"]==pg.K_y
press(pg.K_ESCAPE)
press(pg.K_TAB)
press(pg.K_SPACE)
press(pg.K_KP9)
assert g.input_manager.keypad.bindings["move_forward"]==pg.K_KP9
press(pg.K_ESCAPE)
press(3,True)
press(2,True)
assert g.binding_action=="shoot"
press(0,True)
assert g.input_manager.pad.bindings["shoot"]==0
press(pg.K_ESCAPE)
press(1,True)
assert g.state==GameState.MAP_SELECT
press(pg.K_RETURN)
press(pg.K_ESCAPE)
press(pg.K_UP)
press(pg.K_UP)
press(pg.K_RETURN)
assert g.paused and g.state==GameState.KEY_CONFIG
press(pg.K_ESCAPE)
assert g.paused and g.state==GameState.PLAYING
"""
