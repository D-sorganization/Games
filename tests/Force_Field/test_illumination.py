"""Lighting data shared by the software and offscreen GL scenery passes."""

import os
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
import pygame as pg


def test_baked_corner_and_sun_direction() -> None:
    from games.Force_Field.src.illumination import SAMPLES, bake

    tiles = np.zeros((20, 20), np.int8)
    tiles[4:16, 10] = 1
    atlas = bake(tiles, None)
    assert atlas.shape == (20 * SAMPLES, 20 * SAMPLES, 2)
    assert np.isfinite(atlas).all()
    assert atlas[9 * SAMPLES, 10 * SAMPLES, 1] == 1
    assert (
        atlas[9 * SAMPLES, 10 * SAMPLES - 2, 0]
        < atlas[9 * SAMPLES, 11 * SAMPLES + 1, 0]
        < atlas[9 * SAMPLES, 14 * SAMPLES, 0]
    )
    assert atlas.min() >= 0


def test_destructible_cover_updates_occlusion() -> None:
    from games.Force_Field.src.illumination import lightmap

    tiles = np.zeros((20, 20), np.int8)
    tiles[8, 8] = 1
    cast = SimpleNamespace(np_grid=tiles, land=None)
    original = lightmap(cast)
    assert lightmap(cast) is original
    tiles[8, 8] = 0
    clear = lightmap(cast)
    assert np.any(clear[:, :, 0] > original[:, :, 0])
    assert (clear[:, :, 0] == 1).all()


def test_sdl_effects() -> None:
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    subprocess.run([sys.executable, __file__], check=True, env=env, timeout=30)


def _contacts() -> None:
    from games.Force_Field.src.illumination import shadow
    from games.Force_Field.src.visibility import Mark, Visibility

    bg = (120, 130, 140)
    screen = pg.Surface((1280, 720))
    screen.fill(bg)
    cover = Visibility()
    cover.depth[:640, :] = 1
    depth = cover.depth.copy()
    shadow(screen, cover, Mark(640, 420, 180, 4), 1)
    pixels = pg.surfarray.array3d(screen)
    assert np.all(pixels[:640] == bg)
    assert np.all(pixels[644, 420] < bg)
    assert np.array_equal(cover.depth, depth)
    assert not screen.get_locked()


def _weather(sector: int) -> None:
    import random

    from games.Force_Field.src.illumination import weather
    from games.Force_Field.src.visibility import Visibility

    screen = pg.Surface((1280, 720))
    p = SimpleNamespace(x=10, y=15, angle=0)
    game = SimpleNamespace(
        screen=screen, level=sector, player=p, sector=SimpleNamespace(clock=15)
    )
    cover = Visibility()
    cover.depth[:640, :] = 0.03
    cast = SimpleNamespace(
        half=0.52, eye=0.5, horizon=360, world=None, land=None, cover=cover
    )
    before = random.getstate()
    weather(cast, game)
    assert random.getstate() == before
    a = pg.surfarray.array2d(screen)
    assert not a[:640].any() and a[640:].any()
    screen.fill(0)
    weather(cast, game)
    np.testing.assert_array_equal(pg.surfarray.array2d(screen), a)
    screen.fill(0)
    game.sector.clock += 10
    weather(cast, game)
    assert (pg.surfarray.array2d(screen) != a).any()


if __name__ == "__main__":
    pg.init()
    _contacts()
    for zone in (1, 2, 3, 5, 13):
        _weather(zone)
    pg.quit()
