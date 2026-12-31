"""Top-level state dispatch loop for Force Field."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import pygame

from games.shared.constants import FPS, GameState

from . import breach_ui

if TYPE_CHECKING:
    from .game import Game


logger = logging.getLogger(__name__)


class Cadence:
    """Convert elapsed milliseconds to fixed ticks without rounding drift."""

    MAX_STEPS = 5

    def __init__(self) -> None:
        self.remainder = 0

    def advance(self, elapsed_ms: int) -> int:
        """Discard whole ticks beyond the catch-up limit after long stalls."""
        if elapsed_ms < 0:
            raise ValueError("Negative frame time")
        count, self.remainder = divmod(self.remainder + elapsed_ms * FPS, 1000)
        return min(count, self.MAX_STEPS)


def run(game: Game) -> None:
    """Execute the main loop until the game stops running."""
    try:
        clock = Cadence()
        while game.running:
            active = game.state == GameState.PLAYING and not game.paused
            entering = game.state != GameState.PLAYING
            run_frame(game)
            if (
                entering
                and game.running
                and game.state == GameState.PLAYING
                and not game.paused
            ):
                from .deploy import prepare

                prepare(game)
            elapsed = game.clock.tick(FPS)
            if not game.running:
                break
            game.pending_ticks = clock.advance(elapsed) if active else 1
    except (RuntimeError, pygame.error, OSError, ValueError, TypeError) as exc:
        logger.critical("CRASH: %s", exc, exc_info=True)
        raise


def run_frame(game: Game) -> None:
    """Dispatch one frame based on the active top-level game state."""
    if game.state == GameState.INTRO:
        _run_intro_frame(game)
    elif game.state == GameState.MENU:
        game.handle_menu_events()
        breach_ui.title(game)
    elif game.state == GameState.KEY_CONFIG:
        game.handle_key_config_events()
        game.ui_renderer.render_key_config(game)
    elif game.state == GameState.MAP_SELECT:
        game.handle_map_select_events()
        game.ui_renderer.render_map_select(game)
    elif game.state == GameState.PLAYING:
        _run_playing_frame(game)
    elif game.state == GameState.LEVEL_COMPLETE:
        game.handle_level_complete_events()
        from . import transit

        if game.state == GameState.LEVEL_COMPLETE and not transit.draw(game):
            game.ui_renderer.render_level_complete(game)
    elif game.state == GameState.GAME_OVER:
        game.handle_game_over_events()
        if game.state == GameState.GAME_OVER:
            game.ui_renderer.render_game_over(game)


def _run_intro_frame(game: Game) -> None:
    """Run one frame of the intro state."""
    game.handle_intro_events()
    if game.state != GameState.INTRO or not game.running:
        return
    if game.intro_start_time == 0:
        game.intro_start_time = pygame.time.get_ticks()
    elapsed = pygame.time.get_ticks() - game.intro_start_time
    game.ui_renderer.render_intro(game.intro_phase, game.intro_step, elapsed)
    game._update_intro_logic(elapsed)


def _run_playing_frame(game: Game) -> None:
    """Run one frame of active gameplay plus rendering."""
    game.game_input_handler.handle_game_events()
    if game.state != GameState.PLAYING or not game.running:
        return
    for _ in range(getattr(game, "pending_ticks", 1)):
        if (
            game.paused
            or game.state != GameState.PLAYING
            or getattr(getattr(game, "wheel", None), "open", False) is True
        ):
            break
        game.update_game()
        if game.damage_flash_timer > 0:
            game.damage_flash_timer -= 1
    if game.state == GameState.PLAYING:
        game.renderer.render_game(game)
