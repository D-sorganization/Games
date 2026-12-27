"""Sector reports must stay legible and interactive in every edition."""

import os
import subprocess
import sys


def test_result_clock_carries_before_formatting() -> None:
    from games.Force_Field.src.debrief import duration

    assert duration(-1) == "0:00.0"
    assert duration(59.99) == "1:00.0"
    assert duration(3724.15) == "1:02:04.2"


def test_reports_and_mouse_paths() -> None:
    subprocess.run(
        [sys.executable, "-c", CHECK],
        env=dict(
            os.environ,
            SDL_VIDEODRIVER="dummy",
            SDL_AUDIODRIVER="dummy",
            FF_SOFTWARE="1",
        ),
        check=True,
        timeout=60,
    )


CHECK = """
import random, numpy as np, pygame as pg
from games.Force_Field.src import debrief,screen_flow
from games.Force_Field.src.game import Game
from games.Force_Field.src.edition import Edition
from games.shared.constants import GameState
from games.shared.sound_manager_base import NullSoundManager
pg.init()
g=Game(NullSoundManager())
def click(rect):
    pg.event.post(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=rect.center))
for e in Edition:
    g.edition=e
    g.start_game()
    g.exit_started=None
    g.kills=50
    g.level_times=[64.8, 81.7]
    g.level=12
    for squad in (True,False):
        g.squad_mode=squad
        g.state=GameState.LEVEL_COMPLETE
        rng=random.getstate()
        g.ui_renderer.render_level_complete(g)
        win=pg.surfarray.array2d(g.screen)
        g.state=GameState.GAME_OVER
        g.ui_renderer.render_game_over(g)
        assert (win!=pg.surfarray.array2d(g.screen)).sum()>5000
        assert g.level==12 and g.kills==50 and rng==random.getstate()
        assert not g.screen.get_locked() and g.screen.get_clip()==g.screen.get_rect()
    click(debrief.MENU)
    screen_flow.handle_game_over_events(g)
    assert g.state==GameState.MENU
    g.state=GameState.LEVEL_COMPLETE
    click(debrief.PLAY)
    screen_flow.handle_level_complete_events(g)
    assert g.state==GameState.PLAYING and g.level==13
    g.state=GameState.GAME_OVER
    click(debrief.PLAY)
    screen_flow.handle_game_over_events(g)
    assert g.state==GameState.PLAYING and g.level==g.selected_start_level
pg.quit()
"""
