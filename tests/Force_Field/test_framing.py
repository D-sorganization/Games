"""Check the foreground passes in isolation without hiding defects behind the HUD."""

import os
import subprocess
import sys

import pytest


@pytest.mark.parametrize("view", ["hands", "shoulder", "meshes", "atlas"])
def test_foreground(view: str) -> None:
    """Both cameras must leave room for aiming and the two resource panels."""
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    result = subprocess.run(
        [sys.executable, "-c", PROBE, view], env=env, check=False, timeout=50
    )

    if result.returncode == 77:
        pytest.skip("3D device unavailable")
    result.check_returncode()


PROBE = """
import sys
import pygame as pg
from games.Force_Field.src import armory, arsenal, breach_ui, camera
from games.Force_Field.src import crew, instruments, motion, performers, rig
from games.Force_Field.src.game import Game
from games.shared.sound_manager_base import NullSoundManager

pg.init()
view = sys.argv[1]
if view == 'atlas':
    pg.display.set_mode((1,1))
    for name in (*armory.MIDWAY, "c4"):
        item = armory.receiver(name,512)
        islands = pg.mask.from_surface(item,160).connected_components(70)
        assert len(islands) == 1, (name, [m.count() for m in islands])
    sys.exit(0)

g=Game(NullSoundManager())
g.start_game()
p=g.player
g.entity_manager.reset()
aim=pg.Rect(617,337,46,46)
if view=='meshes':
    g.renderer.render_game(g)
    world=g.raycaster.world
    if not world or not world.actors:
        sys.exit(77)
class Recorder(pg.Surface):
    def blit(self,image,dest,*args,**kwargs):
        point=dest.topleft if isinstance(dest,pg.Rect) else dest
        self.last_box=image.get_rect(topleft=point)
        return super().blit(image,dest,*args,**kwargs)
g.screen=Recorder((1280,720),pg.SRCALPHA)
# Muzzle flashes, shield refraction and beams can intentionally cross the reticle.
tips=[]
motion.discharge=lambda g,x,y,scale:tips.append(pg.Vector2(x,y))
def check(third):
    g.screen.fill(0)
    if view=='meshes':
        (performers.leader if third else arsenal.foreground)(g,world)
    else:
        (camera.draw if third else breach_ui.viewmodel)(g)
    for area in [instruments.RUNNER,instruments.RIFT,instruments.WEAPON,aim]:
        mask=pg.mask.from_surface(g.screen.subsurface(area),128)
        assert not mask.count(), (view,third,g.hero,p.current_weapon,area,mask.count())
    bounds=g.screen.get_bounding_rect(128)
    assert bounds.height>95 and (not third or bounds.bottom<720),bounds

if view in ('hands','meshes'):
    for index, key in enumerate(rig.WEAPONS):
        p.current_weapon=p.last_fired=key
        p.bob_phase=index
        p.sway_amount=-1 if index%2 else 1
        for p.shoot_timer in (0,rig.WEAPONS[key]['cooldown']):
            check(False)
            if view=='hands':
                # The end of the barrel follows the rotated receiver, independent
                # of camera sway, layout margins and variable atlas cell sizes.
                width=armory.width_for(key)
                _,_,mx,my=rig.TOOLS.get(key,rig.DEFAULT)
                h=armory.receiver(key,width).get_height()
                offset=pg.Vector2((.5-mx)*width,(my-.5)*h)
                tip=tips[-1]-g.screen.last_box.center
                assert abs(tip.length()-offset.length())<14,(key,tip,offset)
                if not p.shoot_timer:
                    assert offset.distance_to(tip)<=2,(key,tip,offset)
if view in ('shoulder','meshes'):
    p.shoot_timer=0
    for g.hero in crew.NAMES:
        for p.current_weapon in ('boozer','polesaw'):
            p.bob_phase=2.6
            check(True)
            p.crouched=True
            check(True)
            p.crouched=False
            p.is_moving=True
            check(True)
            p.is_moving=False
pg.quit()
"""


def test_boot_contact_fades_on_jump() -> None:
    """Keep the shadow on the ground, away from the HUD, and out of pits."""
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    subprocess.run([sys.executable, "-c", FOOTING], env=env, check=True, timeout=15)


FOOTING = """
import pygame as pg

from games.Force_Field.src.illumination import footprint

screen = pg.Surface((1280,720))
values = []
for lift in (0.0, 0.4, 0.67, 1.6, 0.0):
    screen.fill("white")
    footprint(screen, 425, 695, 316, lift)
    assert screen.get_at((319,695)).r == 255
    assert screen.get_at((425,719)).r == 255
    values.append(screen.get_at((425,695)).r)
assert values[0] < values[1] < values[2] < values[3] == 255
assert values[-1] == values[0]
"""
