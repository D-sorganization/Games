"""Run a real actor pass independently of the pytest SDL mocks."""

import os
import subprocess
import sys


def test_actor_depth():
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    subprocess.run([sys.executable, "-c", PLAY], env=env, check=True, timeout=60)


PLAY = """
from games.Force_Field.src import models, world
from games.Force_Field.src.game import Game
from games.Force_Field.src.scouts import Scout
from games.shared.sound_manager_base import NullSoundManager
import pygame as pg, math, numpy as np
pg.init()
if world.device():
    g=Game(NullSoundManager())
    g.enhanced=True
    g.start_game()
    g.entity_manager.reset()
    p,c=g.player,g.raycaster
    p.x,p.y,p.angle=20.5,12.5,math.pi/2
    c.draw(g,0)
    before=c.cover.depth.copy()
    cat=Scout("Pixel",20.5,14,-1.2)
    g.sector.scouts.cats=[cat]
    c.draw(g,0)
    visible=c.cover.depth<before-.01
    assert visible.sum()>1000
    a=c.cover.depth.copy()
    cat.moving=True
    cat.stride=1.2
    c.draw(g,0)
    assert np.count_nonzero(c.cover.depth!=a)>250
    from games.Force_Field.src.arsenal import foreground
    from games.Force_Field.src.performers import leader
    p.switch_weapon("laser")
    def snapshot():
        g.screen.fill(0)
        foreground(g,c.world)
        return pg.image.tostring(g.screen,"RGB")
    first=snapshot()
    cache=c.world.actors.last_pose
    assert snapshot()==first and c.world.actors.last_pose is cache
    p.last_fired="laser"
    p.shoot_timer=1
    p.impact_ticks=9
    assert snapshot()!=first and c.world.actors.last_pose is not cache
    leader(g,c.world)
    assert c.world.actors.last_rect.centerx<640
    c.set_render_scale(2)
    c.draw(g,0)
    snapshot()
    assert c.world.actors.last_image.get_size()==(1280,720)
    assert c.world.ctx.error=="GL_NO_ERROR"
"""


def test_windows_bundle(monkeypatch):
    """Exercise the spec on Linux without starting a cross-platform build."""
    import runpy
    from pathlib import Path
    from unittest.mock import Mock

    root = Path(__file__).resolve().parents[2] / "src/games/Force_Field"
    analysis = Mock()
    monkeypatch.setattr(sys, "platform", "win32")
    runpy.run_path(
        str(root / "Force Field.spec"),
        init_globals=dict(
            SPECPATH=str(root), Analysis=analysis, PYZ=Mock(), EXE=Mock()
        ),
    )
    options = analysis.call_args.kwargs
    assert "glcontext.wgl" in options["hiddenimports"]
    assert ("assets", "games/Force_Field/assets") in options["datas"]
    for stage in ("vert", "frag"):
        assert (
            (root / "assets" / ("actor." + stage))
            .read_text()
            .startswith("#version 330")
        )
