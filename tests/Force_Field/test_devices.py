"""Alternate inputs use the same gameplay actions as keyboard controls."""

import os
import subprocess
import sys


def test_keypad_and_pad(tmp_path):
    subprocess.run(
        [sys.executable, "-c", PLAY],
        check=True,
        timeout=45,
        cwd=tmp_path,
        env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"),
    )


PLAY = """
import pygame as pg
from games.Force_Field.src.game import Game
from games.Force_Field.src.game_loop import run_frame
from games.shared.constants import GameState
from games.shared.sound_manager_base import NullSoundManager
from games.Force_Field.src.input_manager import InputManager
pg.init()
g=Game(NullSoundManager())
g.state=GameState.MENU
def key(k):
    pg.event.post(pg.event.Event(pg.KEYDOWN,key=k))
    run_frame(g)
def pad(b):
    pg.event.post(pg.event.Event(pg.JOYBUTTONDOWN,button=b))
    run_frame(g)
key(pg.K_KP_ENTER)
assert g.state==GameState.MAP_SELECT
key(pg.K_KP2)
assert g.setup_row==1
key(pg.K_KP_ENTER)
assert g.state==GameState.PLAYING
m=g.input_manager
m.pad.bind("jump",1)
assert InputManager().pad.bindings["dash"]==0
pad(1)
assert g.player.elevation>0
m.keypad.bind("camera",pg.K_KP0)
key(pg.K_KP0)
assert g.third_person
m.pad.bind("pause",3)
pad(3)
assert g.paused
pad(0)
assert not g.paused
keys={pg.K_KP8:True}
pg.key.get_pressed=lambda:keys
assert m.is_action_pressed("move_forward")
m.bind_key("move_backward",pg.K_KP8)
assert not m.is_action_pressed("move_forward")
assert m.is_action_pressed("move_backward")
assert m.pad.bindings["pause"]==3
m.pad.reset()
assert InputManager().pad.bindings["pause"]==7
"""
