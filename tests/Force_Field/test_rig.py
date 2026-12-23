"""Validate the production pose resolver in a real SDL subprocess."""

import os
import subprocess
import sys
from pathlib import Path


def test_manifest():
    env = dict(
        os.environ,
        PYTHONPATH=str(Path(__file__).resolve().parents[2] / "src"),
        SDL_VIDEODRIVER="dummy",
        SDL_AUDIODRIVER="dummy",
    )
    subprocess.run([sys.executable, "-c", CHECK], env=env, timeout=30, check=True)


CHECK = """
import pygame as pg
from games.Force_Field.src import rig
from games.Force_Field.src.player import Player
pg.init()
pg.display.set_mode((1,1))
assert rig.validate()==5*10*17
for name in rig.HEIGHTS:
    assert {rig.source(name,i)[0] for i in range(12)} == {name.lower()}
    assert rig.frame(name,4).get_height() < rig.frame(name,1).get_height()
    assert len({pg.image.tobytes(rig.frame(name,i),"RGBA") for i in range(12)}) == 12
p=Player(2,2,0)
for field,state in (("crouched","crouch"),("dash_active","dash")):
    setattr(p,field,True)
    p.bob_phase=1.2
    p.zoomed=True
    saved=rig.select(p)
    p.zoomed=False
    assert rig.select(p)==saved==state and p.bob_phase==1.2
    setattr(p,field,False)
from unittest.mock import patch
with patch.object(rig,"art",side_effect=FileNotFoundError):
    assert rig.load("missing").get_bounding_rect().width>0
"""
