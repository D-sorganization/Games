"""CPU parity at real gallery, stair, wall-top and cascade pixels without OpenGL."""

import os
import subprocess
import sys


def test_software_gallery() -> None:
    env = dict(
        os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", FF_SOFTWARE="1"
    )
    subprocess.run([sys.executable, "-c", PLAY], check=True, env=env, timeout=60)


PLAY = """
import math, random
from unittest.mock import patch
import pygame as pg
import numpy as np
from games.Force_Field.src import world, foundry, screen_flow
from games.Force_Field.src.game import Game
from games.Force_Field.src.edition import Edition
from games.shared.sound_manager_base import NullSoundManager
from games.shared.constants import GameState
pg.init()
g = Game(NullSoundManager())
g.state=GameState.MENU
g.edition=Edition.TERRAIN
def key(code):
    pg.event.post(pg.event.Event(pg.KEYDOWN,key=code))
    screen_flow.handle_menu_events(g)

key(pg.K_LEFT)
assert g.cpu_foundry and not g.gpu_scenery
with patch.object(world,"device",side_effect=AssertionError("CPU must not request GL")):
    for level in (1,2,3):
        random.seed(90)
        g.selected_start_level=level
        g.start_game()
        g.entity_manager.reset()
        cast,p,land = g.raycaster,g.player,g.game_map.terrain
        assert land.site and land.crates
        p.x,p.y,p.angle=20.5,17.5,math.pi/2
        for quality in (1,2,4,8):
            cast.set_render_scale(quality)
            cast.draw(g,0)
            assert cast.world is None
            assert cast.cover.depth[640,360] > 4
            # An uphill sightline meets the roof while the lower lane remains open.
            assert .45 < cast.cover.depth[640,30] < 3.5,cast.cover.depth[640,30]
            assert not np.isnan(cast.cover.depth).any()
            assert not g.screen.get_locked()
        cast.set_render_scale(2)
        p.x,p.y,p.angle,p.upper=20.5,20.5,0,True
        cast.draw(g,0)
        assert 1.15 < cast.cover.depth[640,660] < 1.26
        p.x,p.y,p.angle,p.upper=20.5,13.5,math.pi/2,False
        cast.draw(g,0)
        before=pg.surfarray.array2d(g.screen)
        land.clock+=30
        cast.draw(g,0)
        updated=pg.surfarray.array2d(g.screen)
        assert np.count_nonzero(before[:300,:360]!=updated[:300,:360])>200
        x,y=next(iter(land.crates))
        p.x,p.y,p.angle=x+.5,y-1.5,math.pi/2
        cast.draw(g,0)
        assert abs(cast.cover.depth[640,360]-1.5)<.03
        foundry.impact(g,x,y,60)
        cast.draw(g,0)
        assert cast.cover.depth[640,360]>1.8
    key(pg.K_RIGHT)
    assert not g.gpu_scenery and not g.cpu_foundry
    g.start_game()
    assert not g.game_map.terrain.site

g.edition=Edition.BREACH
g.start_game()
assert g.game_map.terrain.site
g.renderer.render_game(g)
assert not g.raycaster.world
pg.quit()
"""
