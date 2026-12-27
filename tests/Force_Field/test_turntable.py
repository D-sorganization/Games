"""Every combatant has real silhouettes, windups and recoil in a no-GL session."""

import math
import os
import subprocess
import sys

from games.Force_Field.src.bot import Bot
from games.Force_Field.src.sector import GUARDS


def test_selection_respects_angle_and_status() -> None:
    from games.Force_Field.src.turntable import exposure

    b = Bot(7, 4, 1, "beast")
    b.angle = math.pi
    b.walk_animation = 0
    assert exposure(b, 0, 0, 0) == ("beast", 0, 0)
    b.angle = -math.pi / 2
    assert exposure(b, 0, 0, 0)[1] == 2
    assert exposure(b, 0, 1, 0)[2] == 6
    b.shoot_animation = 1
    assert exposure(b, 0, 0, 0)[2] == 7
    b.frozen = 30
    assert exposure(b, 0, 0, 0)[2] == 0
    b.variant = 1
    assert exposure(b, 0, 0, 0)[0] == GUARDS[1]


def test_authored_detail_survives_distance_bands() -> None:
    from games.Force_Field.src.bestiary import SKINS, build
    from games.Force_Field.src.models import Pose

    for key in SKINS:
        b = Bot(10, 6, 1, "boss" if key in GUARDS else key)
        if key in GUARDS:
            b.variant = GUARDS.index(key)
        near = Pose([], (0, 0, 0))
        far = Pose([], (0, 0, 0))
        build(near, b, 100, 1, False)
        build(far, b, 100, 1, True)
        assert len(near.parts) > len(far.parts)
        assert all(abs(part[1]) < 1.1 for part in near.parts)
        assert len(near.parts) > 55 or key in ("ball", "manta", "ghost")
        # Contact shadows are transparent screen effects rather than solid discs.
        assert not any(t[2] == 0.006 and t[3] == 0.277 for t in near.parts)


def test_offline_animations_need_no_gl() -> None:
    env = dict(
        os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", FF_SOFTWARE="1"
    )
    subprocess.run([sys.executable, "-c", SCENE], check=True, env=env, timeout=40)


SCENE = """
from unittest.mock import patch
import sys,os
import pygame as pg
from games.Force_Field.src import bestiary,turntable,world
from games.Force_Field.src.game import Game
from games.Force_Field.src.edition import Edition
from games.shared.sound_manager_base import NullSoundManager
from games.Force_Field.src.bot import Bot
pg.init()
g=Game(NullSoundManager())
with patch.object(world,'device',return_value=None):
    for name in bestiary.SKINS:
        sheet=turntable.frames(name)
        assert len(sheet)==64
        for cel in sheet:
            image=cel.image
            assert image.get_width()>30 and image.get_height()>40
            assert image.get_bounding_rect().width>28
            assert not image.get_locked()
        initial=pg.image.tobytes(sheet[0].image,"RGBA")
        assert any(pg.image.tobytes(cel.image,"RGBA")!=initial for cel in sheet[1:8])
    for g.edition in Edition:
        g.start_game()
        g.entity_manager.reset()
        p=g.player
        p.x,p.y,p.angle=5.5,4.5,0
        g.raycaster.np_grid[1:11,1:11]=0
        foe=Bot(8.5,4.5,1,"cyber_demon")
        g.entity_manager.add_bot(foe)
        for distance in (3.,.38,.13,.071):
            foe.x=p.x+distance
            for key in ("frozen","burning","gel","saturated"):
                setattr(foe,key,True)
                g.raycaster.draw(g,0)
                assert not g.screen.get_locked()
                setattr(foe,key,False)
    from games.Force_Field.src import screen_flow,breach_ui
    g.edition=Edition.CLASSIC
    assert g.animated_sprites
    pg.event.post(pg.event.Event(pg.KEYDOWN,key=pg.K_m))
    screen_flow.handle_menu_events(g)
    assert not g.animated_sprites
    g.raycaster.draw(g,0)
    point=breach_ui.actors_button().center
    pg.event.post(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=point))
    screen_flow.handle_menu_events(g)
    assert g.animated_sprites
    assert 'moderngl' not in sys.modules
pg.quit()
"""
