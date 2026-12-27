"""Readability, cooldown state, fog-of-war and animated menu invariants."""

import os
import subprocess
import sys
from types import SimpleNamespace

import pytest

from games.Force_Field.src import constants as cfg


@pytest.mark.parametrize("key", list(cfg.WEAPONS))
def test_display_matches_live_resource(key: str) -> None:
    from games.Force_Field.src.instruments import magazine
    from games.Force_Field.src.player import Player

    player = Player(1, 1, 0)
    player.current_weapon = key
    spec = cfg.WEAPONS[key]
    state = player.weapon_state[key]
    if key == "plasma":
        state["heat"] = 0.65
        assert magazine(player).ratio == pytest.approx(0.65)
        state["overheated"] = True
        assert magazine(player).mode == "COOLING"
        return
    status = magazine(player)
    assert status.ratio == 1 and status.value == str(spec["clip_size"])
    state["clip"] = 0
    player.reload()
    assert magazine(player).ratio == 0
    state["reload_timer"] = spec["reload_time"] // 2
    status = magazine(player)
    assert status.mode == "RELOADING" and abs(status.ratio - 0.5) < 0.02
    state["reload_timer"] = -1
    assert magazine(player).ratio == 1


def test_radar_clamps_distant_objective() -> None:
    from games.Force_Field.src.chart import radar

    p = SimpleNamespace(x=5.5, y=4.5)
    cx, cy = radar(p, p.x, p.y)
    assert radar(p, p.x + 1, p.y) == (cx + 8, cy)
    assert radar(p, p.x + 40, p.y) is None
    assert radar(p, p.x + 40, p.y, pin=True) == (cx + 61, cy)


def test_hud_layout_and_font_bounds() -> None:
    env = dict(
        os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", FF_SOFTWARE="1"
    )
    subprocess.run([sys.executable, "-c", SCENE], check=True, env=env, timeout=40)


SCENE = """
import pygame as pg
from games.Force_Field.src import instruments, crew, constants as cfg, chart
from games.Force_Field.src.game import Game
from games.shared.sound_manager_base import NullSoundManager
pg.init()
g=Game(NullSoundManager())
g.squad_mode=True
g.start_game()
for key in cfg.WEAPONS:
    g.player.current_weapon=key
    g.hero=crew.NAMES[list(cfg.WEAPONS).index(key)%len(crew.NAMES)]
    g.player.secondary_cooldown=0
    g.player.health=17
    before=g.screen.get_clip()
    instruments.draw(g)
    chart.draw(g)
    assert before==g.screen.get_clip() and not g.screen.get_locked()
    assert g.screen.get_rect().contains(instruments.WEAPON)
    assert instruments.WEAPON.right <= 1260
    assert not instruments.WEAPON.colliderect(instruments.RUNNER)
    assert not instruments.RUNNER.colliderect(instruments.RIFT)
g.player.current_weapon='bubble'
g.screen.fill((0,0,0))
g.entity_manager.reset()
g.visited_cells.clear()
chart.draw(g)
fog=pg.surfarray.array2d(g.screen)
p=g.player
from games.Force_Field.src.bot import Bot
g.entity_manager.add_bot(Bot(p.x+1,p.y,1,'zombie'))
chart.draw(g)
import numpy as np
assert (fog==pg.surfarray.array2d(g.screen)).all()
g.visited_cells.add((int(p.x+1),int(p.y)))
chart.draw(g)
assert (fog!=pg.surfarray.array2d(g.screen)).any()
pg.quit()
"""


def test_pause_kit_and_map() -> None:
    env = dict(
        os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", FF_SOFTWARE="1"
    )
    subprocess.run([sys.executable, "-c", PAUSED], check=True, env=env, timeout=30)


PAUSED = """
import pygame as pg, numpy as np
from games.Force_Field.src import field_guide,constants as cfg,ui_overlay_views
from games.Force_Field.src.game import Game
from games.shared.sound_manager_base import NullSoundManager
pg.init()
g=Game(NullSoundManager())
g.start_game()
g.paused=True
g.input_manager.bindings['next_weapon']=pg.K_BACKSPACE
def render():
    g.screen.fill(0)
    field_guide.draw(g)
    assert not g.screen.get_locked() and g.screen.get_clip()==g.screen.get_rect()
    return pg.surfarray.array2d(g.screen)
for name in cfg.WEAPONS:
    g.player.current_weapon=name
    frame=render()
    assert np.count_nonzero(frame[860:])>20000
assert np.count_nonzero(frame[:430])>20000
g.screen.fill(0)
g.ui_renderer.render_hud(g)
assert not g.screen.get_locked()
assert np.count_nonzero(pg.surfarray.array2d(g.screen)[865:1250,70:620])>20000
g.squad_mode=True
assert not np.count_nonzero(render()[:430])
for n in range(5):
    assert not ui_overlay_views.pause_rect(n).colliderect(field_guide.GUIDE)
    assert not ui_overlay_views.pause_rect(n).colliderect(field_guide.PLAN)
pg.quit()
"""
