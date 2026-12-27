"""Switch with a tap or use a paused, remappable eight-way equipment selector."""

import os
import subprocess
import sys


def test_tap_hold_cancel_and_pad() -> None:
    env = dict(
        os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", FF_SOFTWARE="1"
    )
    subprocess.run([sys.executable, "-c", SCENE], check=True, env=env, timeout=45)


SCENE = """
import pygame as pg
from unittest.mock import patch
from games.Force_Field.src import constants as cfg, wheel, devices
from games.Force_Field.src.game import Game
from games.Force_Field.src.game_loop import run_frame
from games.Force_Field.src.edition import Edition
from games.shared.sound_manager_base import NullSoundManager
from games.shared.constants import GameState
pg.init()
g=Game(NullSoundManager())
g.edition=Edition.CLASSIC
g.start_game()
g.state=GameState.PLAYING
g.unlocked_weapons=set(cfg.WEAPONS)
g.player.switch_weapon("pistol")
pg.event.clear()
def send(event,**values):
    pg.event.post(pg.event.Event(event,**values))
    run_frame(g)
def key(code):
    send(pg.KEYDOWN,key=code)
def release(code):
    send(pg.KEYUP,key=code)
key(pg.K_TAB)
release(pg.K_TAB)
assert not g.wheel.open and g.player.current_weapon=="rifle"
g.input_manager.bindings["next_weapon"]=pg.K_F12
key(pg.K_F12)
g.wheel.held_since-=wheel.HOLD+15
timer=g.sector.clock
start=g.player.angle
send(pg.MOUSEMOTION,rel=(125,0))
assert g.wheel.open and timer==g.sector.clock and start==g.player.angle
assert g.wheel.current=="shotgun"
send(pg.MOUSEWHEEL,y=-1)
assert g.wheel.current==list(cfg.WEAPONS)[10]
release(pg.K_F12)
assert not g.wheel.open and g.player.current_weapon==list(cfg.WEAPONS)[10]
before=g.player.current_weapon
key(pg.K_F12)
g.wheel.held_since-=wheel.HOLD+4
key(pg.K_ESCAPE)
release(pg.K_F12)
assert not g.paused and g.player.current_weapon==before
button=g.input_manager.pad.bindings["next_weapon"]
send(pg.JOYBUTTONDOWN,button=button)
g.wheel.held_since-=wheel.HOLD+45
send(pg.JOYHATMOTION,value=(1,0))
assert g.wheel.open and g.wheel.current!=before
target=g.wheel.current
send(pg.JOYBUTTONUP,button=button)
assert g.player.current_weapon==target and not g.wheel.open
key(pg.K_F12)
g.wheel.held_since-=wheel.HOLD+80
send(pg.WINDOWFOCUSLOST)
assert g.paused and not g.wheel.open
g.paused=False
# Releasing an SDL trigger is reported as a logical button-up, too.
pad=object.__new__(devices.Controller)
pad.triggers=set()
def trigger(value):
    return pad.translate(pg.event.Event(pg.CONTROLLERAXISMOTION,axis=5,value=value))
assert trigger(29000).button==11
assert trigger(0).type==pg.JOYBUTTONUP
g.unlocked_weapons={"pistol"}
g.player.switch_weapon("pistol")
key(pg.K_F12)
g.wheel.held_since-=wheel.HOLD+55
for code in (pg.K_DOWN,pg.K_LEFT,pg.K_UP,pg.K_RIGHT):
    key(code)
    assert g.wheel.current=="pistol"
release(pg.K_F12)
assert g.player.current_weapon=="pistol"
pg.quit()
"""
