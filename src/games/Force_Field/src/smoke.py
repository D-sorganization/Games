"""Exercise real SDL and bundled resources in a disposable game directory."""

import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pygame as pg

from games.shared.constants import GameState
from games.shared.game_launcher import setup_game_path

from .crew import NAMES
from .edition import Edition
from .game import Game
from .game_loop import run_frame
from .midway import MIDWAY
from .wheel import HOLD


def smoke() -> None:
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    pg.init()
    root = setup_game_path(__file__, True)
    if getattr(sys, "frozen", False):
        if root != Path(vars(sys)["_MEIPASS"]) or not all(
            (root / "games/Force_Field/assets/breach" / f"{name.lower()}.png").is_file()
            for name in (*NAMES, "family_sleeves")
        ):
            raise RuntimeError("Missing packaged atlas")
    previous = Path.cwd()
    with TemporaryDirectory() as folder:
        try:
            os.chdir(folder)
            for edition in Edition:
                exercise(Game(), edition)
                pg.display.quit()
                pg.display.init()
        finally:
            os.chdir(previous)
            pg.quit()
    print("Breach, Classic and Terrain Classic passed")


def exercise(game: Game, edition: Edition) -> None:
    def key(code: int) -> None:
        pg.event.post(pg.event.Event(pg.KEYDOWN, key=code, unicode=""))
        run_frame(game)

    run_frame(game)
    key(pg.K_SPACE)
    game.edition = edition
    key(pg.K_RETURN)
    assert game.state == GameState.MAP_SELECT
    key(pg.K_F2)
    assert game.state == GameState.KEY_CONFIG
    run_frame(game)
    key(pg.K_ESCAPE)
    key(pg.K_p)
    assert tuple(game.loadout) == MIDWAY
    game.selected_lives = 2
    key(pg.K_RETURN)
    assert game.player.current_weapon == MIDWAY[0]
    key(pg.K_TAB)
    game.wheel.held_since -= HOLD + 1
    run_frame(game)
    assert game.wheel.shown and set(MIDWAY).issubset(game.wheel.slots)
    pg.event.post(pg.event.Event(pg.KEYUP, key=pg.K_TAB))
    run_frame(game)
    assert not game.wheel.open
    print("Midway preset and weapon wheel passed")
    game.third_person = True
    run_frame(game)
    key(pg.K_ESCAPE)
    assert game.paused
    game.save_game()
    assert game.load_checkpoint()
    key(pg.K_ESCAPE)
    assert not game.paused
    for _ in range(2):
        game.player.invincible = False
        game.player.take_damage(1000)
        run_frame(game)
        if game.lives:
            assert game.player.alive and game.lives == 1
    assert game.state == GameState.GAME_OVER
    run_frame(game)
