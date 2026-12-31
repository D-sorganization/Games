"""Exercise specialty weapon art at the same projection across software editions."""

import os
import subprocess
import sys


def test_visible_payloads_and_traps() -> None:
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    subprocess.run([sys.executable, "-c", SCENE], env=env, check=True, timeout=45)


SCENE = """
import pygame as pg, random, numpy as np
from games.Force_Field.src import midway, armory
from games.Force_Field.src.game import Game
from games.Force_Field.src.bot import Bot
from games.Force_Field.src.edition import Edition
from games.shared.sound_manager_base import NullSoundManager

pg.init()
game = Game(NullSoundManager())
for edition in (Edition.CLASSIC, Edition.TERRAIN):
    random.seed(9)
    game.edition = edition
    game.start_game()
    game.entity_manager.reset()
    p,cast = game.player,game.raycaster
    p.x,p.y,p.angle = 20.5,13.5,0
    cast.np_grid[10:16,16:28] = 0
    if game.game_map.terrain:
        game.game_map.terrain.z.fill(0)
    images = set()
    for name in midway.MIDWAY:
        icon = armory.receiver(name,300)
        assert icon.get_at((1,1)).a < 20
        assert icon.get_bounding_rect(min_alpha=120).width > 200
        shot = midway.Trick(game,name,0,False)
        shot.x = 24.5
        game.entity_manager.projectiles = [shot]
        cast.draw(game,0)
        data = pg.surfarray.array2d(game.screen)[580:700,300:420]
        images.add(data.tobytes())
    assert len(images)==6, len(images)
    from games.Force_Field.src import breach_ui, instruments
    p.switch_weapon("boozer")
    p.last_fired="boozer"
    for step in range(20):
        p.shoot_timer=max(0,armory.WEAPONS["boozer"]["cooldown"]-step)
        p.bob_phase=step*.34
        p.sway_amount=-1 if step%2 else 1
        game.screen.fill((0,0,0))
        breach_ui.viewmodel(game)
        assert pg.surfarray.array3d(game.screen)[555:860,470:601].any()
        panel = game.screen.subsurface(instruments.WEAPON)
        assert not pg.surfarray.array3d(panel).any()
    game.entity_manager.reset()
    mob = Bot(24.5,13.5,1,"zombie")
    game.entity_manager.add_bot(mob)
    def frame(timer):
        mob.suds = timer
        cast.draw(game,0)
        return pg.surfarray.array2d(game.screen)
    assert np.count_nonzero(frame(0)!=frame(100))>300
    cast.np_grid[12:15,22]=1
    assert np.array_equal(frame(0),frame(100))
    assert game.screen.get_clip()==game.screen.get_rect()
pg.quit()
"""


def test_depth_tested_ribbons() -> None:
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    subprocess.run([sys.executable, "-c", RIBBON], check=True, env=env, timeout=30)


RIBBON = """
from types import SimpleNamespace
import pygame as pg, numpy as np
from games.Force_Field.src import ribbons
from games.Force_Field.src.visibility import Visibility
pg.init()
screen=pg.Surface((1280,720))
cover=Visibility()
cover.depth[610:655,:]=.5
pts=[(400,100,4.),(800,600,4.)]
ribbons.stroke(screen,cover,pts,(50,250,230),3)
pixels=pg.surfarray.array2d(screen)
assert not pixels[610:655,:].any()
assert pixels[:610].any() and pixels[655:].any()
assert not screen.get_locked()
screen.fill(0)
cover.depth.fill(3.)
ribbons.stroke(screen,cover,[(320,300,2.),(960,300,6.)],(255,190,20),1)
pixels=pg.surfarray.array2d(screen)
assert pixels[601,300] and not pixels[690,300]
assert not screen.get_locked()
pg.quit()
"""


def test_volley_keeps_a_readable_duck_profile() -> None:
    """The fan should show its beaks without washing out the three nearest ducks."""
    from types import SimpleNamespace

    from games.Force_Field.src import illumination, midway_models, models
    from games.Force_Field.src.player import Player

    duck = SimpleNamespace(
        weapon_type="duck",
        age=6,
        angle=0.0,
        banks=0,
        x=3,
        y=4,
        z=0.5,
        alive=True,
        color=(255, 190, 40),
    )
    g = SimpleNamespace(
        player=Player(2, 4, 0),
        projectiles=[duck] * 5,
        particle_system=SimpleNamespace(blasts=[]),
    )
    lamps = illumination.sources(g, None, 0.5)
    assert 0 < sum(lamp[3] for lamp in lamps) < 0.5
    positions = set()
    for duck.age in range(18):
        root = models.Pose([], (0, 0, 0))
        midway_models.payload(root, duck)
        bill = root.parts[2]
        assert abs(bill[0]) > 0.4 and bill[1] < 0
        positions.add(round(bill[2], 2))
        assert duck.angle == 0
    assert len(positions) > 4
