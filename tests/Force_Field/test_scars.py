"""Wall contacts stick to the actual surface across every renderer."""

import os
import random
import subprocess
import sys
from types import SimpleNamespace

import pytest


def test_first_face_and_bounded_lifetime() -> None:
    from games.Force_Field.src import scars
    from games.Force_Field.src.map import Map
    from games.Force_Field.src.particle_system import ParticleSystem

    arena = Map(20)
    for row in arena.grid[1:-1]:
        row[1:-1] = [0] * 18
    arena.grid[5][7] = 1
    game = SimpleNamespace(game_map=arena, particle_system=ParticleSystem())
    state = random.getstate()
    for _ in range(80):
        scars.stamp(game, (4.5, 5.25), (9.5, 5.75), 0.54, "duck")
    assert len(game.particle_system.scars) == scars.LIMIT
    mark = game.particle_system.scars[-1]
    assert mark.x == pytest.approx(7.0)
    assert mark.y == pytest.approx(5.5)
    assert (mark.nx, mark.ny) == (-1, 0)
    assert mark.cell == (7, 5)
    for _ in range(scars.LIFE):
        game.particle_system.update()
    assert not game.particle_system.scars
    assert state == random.getstate()


def test_occlusion_lifetime_and_destroyed_cover() -> None:
    subprocess.run(
        [sys.executable, "-c", CHECK],
        check=True,
        timeout=40,
        env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"),
    )


CHECK = """
import pygame as pg, numpy as np
from games.Force_Field.src import scars
from games.Force_Field.src.game import Game
from games.Force_Field.src.edition import Edition
from games.shared.sound_manager_base import NullSoundManager
pg.init()
g=Game(NullSoundManager())
for edition in Edition:
    g.edition=edition
    g.cpu_foundry=True
    g.start_game()
    g.entity_manager.reset()
    p,m,c=g.player,g.game_map,g.raycaster
    p.x,p.y,p.angle=4.5,4.5,0
    for row in m.grid[1:-1]:
        row[1:-1]=[0]*(m.size-2)
    m.grid[4][7]=1
    c.np_grid[:]=m.grid
    if m.terrain:m.terrain.z[1:9,1:10]=0
    c.draw(g,0)
    def frame():
        return pg.surfarray.array2d(g.screen)
    before=frame()
    scars.stamp(g,(4.5,4.5),(7.8,4.5),.5,"laser")
    cover=c.cover.depth.copy()
    scars.draw(g)
    assert np.count_nonzero(before!=frame())>50
    assert not g.screen.get_locked() and g.screen.get_clip()==g.screen.get_rect()
    np.testing.assert_array_equal(cover,c.cover.depth)
    g.screen.fill(0)
    c.cover.depth[:]=.3
    scars.draw(g)
    assert not frame().any()
    c.cover.depth[:]=cover
    m.grid[4][7]=0
    scars.draw(g)
    assert not frame().any()
pg.quit()
"""
