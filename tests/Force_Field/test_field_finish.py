import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from games.Force_Field.src.gameplay_runtime import _apply_weapon_pickup
from games.Force_Field.src.input_manager import InputManager
from games.Force_Field.src.player import Player


@pytest.mark.parametrize(
    "mode,found,equip",
    [
        ("never", "rocket", False),
        ("new", "pistol", True),
        ("better", "rocket", True),
        ("better", "pistol", False),
        ("better", "rifle", False),
    ],
)
def test_pickup_preference(tmp_path, mode, found, equip):
    path = str(tmp_path / "input.json")
    manager = InputManager(path)
    assert manager.pickup_mode == "never"
    manager.set_pickup(mode)
    p = Player(1, 1, 0)
    p.current_weapon = "rifle"
    game = SimpleNamespace(
        input_manager=InputManager(path), player=p, unlocked_weapons=set()
    )
    _apply_weapon_pickup(game, found)
    assert found in game.unlocked_weapons
    assert p.current_weapon == (found if equip else "rifle")
    p.current_weapon = "laser"
    reserve = p.ammo[found]
    _apply_weapon_pickup(game, found)
    assert p.current_weapon == "laser" and p.ammo[found] > reserve


def test_gate_and_options(tmp_path):
    env = dict(
        os.environ,
        PYTHONPATH=str(Path(__file__).resolve().parents[2] / "src"),
        SDL_VIDEODRIVER="dummy",
        SDL_AUDIODRIVER="dummy",
    )
    subprocess.run(
        [sys.executable, "-c", CHECK], env=env, check=True, cwd=tmp_path, timeout=35
    )


CHECK = """
import pygame as pg
from unittest.mock import patch
from games.Force_Field.src import game_loop, wizard
from games.Force_Field.src.game import Game
from games.shared.constants import GameState
from games.shared.sound_manager_base import NullSoundManager
pg.init()
g=Game(NullSoundManager())
wizard.launch(g)
for event in [pg.event.Event(pg.KEYDOWN,key=pg.K_p),
    pg.event.Event(pg.JOYBUTTONDOWN,button=5),
    pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=wizard.PICKUP.center)]:
    old=g.input_manager.pickup_mode
    pg.event.post(event)
    game_loop.run_frame(g)
    assert old!=g.input_manager.pickup_mode
assert g.input_manager.pickup_mode=="never"
for g.enhanced in (True,False):
    g.start_game()
    g.state=GameState.PLAYING
    g.portal=dict(x=g.player.x,y=g.player.y)
    with patch('pygame.time.get_ticks',return_value=3000):
        g.update_game()
    assert g.state==GameState.LEVEL_COMPLETE
    with patch("pygame.time.get_ticks",return_value=3550):
        game_loop.run_frame(g)
    assert g.exit_started==3550
    frames=[]
    for elapsed in (220,600,990):
        with patch('pygame.time.get_ticks',return_value=3550+elapsed):
            game_loop.run_frame(g)
            frames.append(pg.image.tobytes(g.screen,'RGB'))
    assert len(set(frames))==3 and len(g.level_times)==1
    if not g.enhanced:
        with patch('pygame.time.get_ticks',return_value=5350):
            game_loop.run_frame(g)
        assert g.exit_started is None and g.state==GameState.LEVEL_COMPLETE
        continue
    level=g.level
    for key in (pg.K_SPACE,pg.K_RETURN):
        pg.event.post(pg.event.Event(pg.KEYDOWN,key=key))
        with patch('pygame.time.get_ticks',return_value=4570):
            game_loop.run_frame(g)
        if key==pg.K_SPACE:
            assert g.level==level and g.state==GameState.LEVEL_COMPLETE
    assert g.level==level+1 and g.state==GameState.PLAYING
"""
