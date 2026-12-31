"""State- and screen-level flow handlers for Force Field."""

from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING

import pygame

from games.shared.constants import DIFFICULTIES, MAP_SIZES, GameState

from . import breach_ui, devices, outfitter
from .edition import Edition

if TYPE_CHECKING:
    from .game import Game


MAP_SELECT_ROW_HEIGHT = 50
MAP_SELECT_TOP = 150 - MAP_SELECT_ROW_HEIGHT // 2
MAP_SELECT_ROWS = 4
INTRO_PHASE_DURATION_MS = 3000
INTRO_SLIDE_DURATIONS_MS = (8000, 10000, 4000, 4000)


def menu_events(game: Game | None = None) -> Iterator[pygame.event.Event]:
    """Translate the pad hat and face buttons into normal menu actions."""
    for event in devices.events(game) if game is not None else pygame.event.get():
        # SDL duplicates wheel turns as mouse button 4/5 plus a wheel event.
        if event.type == pygame.MOUSEBUTTONDOWN and getattr(event, "button", 1) in (
            4,
            5,
        ):
            continue
        key = devices.MENU_KEYS.get(event.key) if event.type == pygame.KEYDOWN else None
        if event.type == pygame.JOYBUTTONDOWN:
            key = {
                0: pygame.K_RETURN,
                6: pygame.K_F2,
                1: pygame.K_ESCAPE,
                2: pygame.K_SPACE,
                3: pygame.K_TAB,
                4: pygame.K_s,
                5: pygame.K_c,
                8: pygame.K_a,
                9: pygame.K_o,
                7: pygame.K_ESCAPE,
            }.get(event.button)
        elif event.type == getattr(pygame, "JOYHATMOTION", None):
            key = {
                (0, 1): pygame.K_UP,
                (0, -1): pygame.K_DOWN,
                (-1, 0): pygame.K_LEFT,
                (1, 0): pygame.K_RIGHT,
            }.get(event.value)
        if key is not None:
            yield pygame.event.Event(pygame.KEYDOWN, key=key, unicode="")
        else:
            yield event


def handle_intro_events(game: Game) -> None:
    """Handle intro-state input and exit conditions."""
    for event in menu_events(game):
        if event.type == pygame.QUIT:
            game.ui_renderer.release_intro_video()
            game.running = False
        elif event.type == pygame.KEYDOWN and event.key in (
            pygame.K_SPACE,
            pygame.K_RETURN,
            pygame.K_ESCAPE,
        ):
            game.ui_renderer.release_intro_video()
            game.state = GameState.MENU
        elif event.type == pygame.MOUSEBUTTONDOWN:
            game.ui_renderer.release_intro_video()
            game.state = GameState.MENU


def handle_menu_events(game: Game) -> None:
    """Handle input on the main menu screen."""
    for event in menu_events(game):
        if event.type == pygame.QUIT:
            game.running = False
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                game.state = GameState.MAP_SELECT
            elif event.key == pygame.K_m and game.edition is not Edition.BREACH:
                game.animated_sprites = not game.animated_sprites
            elif event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_TAB):
                game.edition = game.edition.step(-1 if event.key == pygame.K_UP else 1)
            elif game.edition is Edition.TERRAIN and event.key in (
                pygame.K_LEFT,
                pygame.K_RIGHT,
            ):
                game.cycle_scenery(-1 if event.key == pygame.K_LEFT else 1)
            elif event.key == pygame.K_ESCAPE:
                game.running = False
        elif event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            click = event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
            if (
                click
                and game.edition is Edition.TERRAIN
                and breach_ui.scenery_button().collidepoint(event.pos)
            ):
                game.cycle_scenery(1)
                continue
            if (
                click
                and game.edition is not Edition.BREACH
                and breach_ui.actors_button().collidepoint(event.pos)
            ):
                game.animated_sprites = not game.animated_sprites
                continue
            for index, edition in enumerate(Edition):
                if breach_ui.button(index).collidepoint(event.pos):
                    game.edition = edition
                    if click:
                        game.state = GameState.MAP_SELECT
                        return


def handle_map_select_events(game: Game) -> None:
    """Handle selection changes and launch actions on the setup screen."""
    game.ui_renderer.update_start_button(pygame.mouse.get_pos())
    for event in menu_events(game):
        if event.type == pygame.QUIT:
            game.running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_F2:
                from .wizard import launch

                launch(game)
                return
            if outfitter.keyboard(game, event.key):
                continue
            if event.key == pygame.K_ESCAPE:
                game.state = GameState.MENU
            elif event.key == pygame.K_l:
                loaded = game.load_checkpoint()
                game.checkpoint_status = "Loaded" if loaded else "No save"
            elif event.key in (pygame.K_UP, pygame.K_DOWN):
                step = 1 if event.key == pygame.K_DOWN else -1
                game.setup_row = (game.setup_row + step) % MAP_SELECT_ROWS
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                step = 1 if event.key == pygame.K_RIGHT else -1
                _adjust_option(game, game.setup_row, step)
            elif event.key == pygame.K_RETURN:
                _start_selected_game(game)
                return
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if game.ui_renderer.is_start_button_clicked(event.pos):
                _start_selected_game(game)
                return
            if event.button == 1 and outfitter.pointer(game, event.pos):
                continue
            for row in range(MAP_SELECT_ROWS):
                rect = outfitter.setting(row)
                if rect.collidepoint(event.pos):
                    game.arsenal_index = None
                    game.setup_row = row
                    _adjust_option(
                        game,
                        row,
                        -1 if event.button == 3 or event.pos[0] < rect.x + 211 else 1,
                    )
                    break


def handle_level_complete_events(game: Game) -> None:
    """Handle input on the level-complete screen."""
    from .debrief import event_key

    for event in menu_events(game):
        key = event_key(event)
        if event.type == pygame.QUIT:
            game.running = False
        elif key is not None:
            if key in (pygame.K_SPACE, pygame.K_RETURN):
                if game.exit_started is not None:
                    game.exit_started = None
                    return
                game.level += 1
                game.start_level()
                pygame.mouse.set_visible(False)
                pygame.event.set_grab(True)
                game.state = GameState.PLAYING
                return
            elif key == pygame.K_ESCAPE:
                game.state = GameState.MENU


def handle_game_over_events(game: Game) -> None:
    """Handle restart and exit actions after the player dies."""
    game.game_over_timer += 1
    if game.game_over_timer == 120:
        game.sound_manager.play_sound("game_over2")
    from .debrief import event_key

    for event in menu_events(game):
        key = event_key(event)
        if event.type == pygame.QUIT:
            game.running = False
        elif key is not None:
            if key in (pygame.K_SPACE, pygame.K_RETURN):
                game.start_game()
                game.state = GameState.PLAYING
                return
            elif key == pygame.K_ESCAPE:
                game.state = GameState.MENU


def handle_key_config_events(game: Game) -> None:
    from .wizard import handle

    handle(game)


def update_intro_logic(game: Game, elapsed: int) -> None:
    """Advance the intro sequence and perform its timed transitions."""
    if game.intro_phase == 2:
        _update_intro_slides(game, elapsed)
        return
    if (
        game.intro_phase == 1
        and elapsed < 50
        and not getattr(game, "water_played", False)
    ):
        game.sound_manager.play_sound("water")
        game.water_played = True  # type: ignore
    if elapsed <= INTRO_PHASE_DURATION_MS:
        return
    game.intro_phase += 1
    game.intro_start_time = 0
    if game.intro_phase == 2:
        game.ui_renderer.release_intro_video()


def _start_selected_game(game: Game) -> None:
    """Enter gameplay from the map-selection screen."""
    game.start_game()
    game.state = GameState.PLAYING
    pygame.mouse.set_visible(False)
    pygame.event.set_grab(True)


def _adjust_option(game: Game, row: int, step: int) -> None:
    """Only selectable rows may change. Wrap both ways."""
    if row not in range(MAP_SELECT_ROWS) or abs(step) != 1:
        raise ValueError("Invalid setup change")
    fields = (
        "selected_map_size",
        "selected_difficulty",
        "selected_start_level",
        "selected_lives",
    )
    from .chart import ZONES

    values = (MAP_SIZES, tuple(DIFFICULTIES), range(1, len(ZONES) + 1), range(1, 6))[
        row
    ]
    field = fields[row]
    current = getattr(game, field)
    index = values.index(current) if current in values else -1
    setattr(game, field, values[(index + step) % len(values)])
    game.checkpoint_status = ""


def _map_select_row(mouse_y: int) -> int | None:
    """Return the clicked option row, or ``None`` when outside the menu."""
    if not (
        MAP_SELECT_TOP
        <= mouse_y
        < MAP_SELECT_TOP + MAP_SELECT_ROWS * MAP_SELECT_ROW_HEIGHT
    ):
        return None
    return (mouse_y - MAP_SELECT_TOP) // MAP_SELECT_ROW_HEIGHT


def _update_intro_slides(game: Game, elapsed: int) -> None:
    """Advance the phase-2 intro slideshow and its one-shot audio cues."""
    if game.intro_step >= len(INTRO_SLIDE_DURATIONS_MS):
        game.state = GameState.MENU
        return
    duration = INTRO_SLIDE_DURATIONS_MS[game.intro_step]
    if (
        game.intro_step == 0
        and elapsed < 50
        and not getattr(game, "laugh_played", False)
    ):
        game.sound_manager.play_sound("laugh")
        game.laugh_played = True  # type: ignore
    if elapsed <= duration:
        return
    game.intro_step += 1
    game.intro_start_time = 0
    if hasattr(game, "laugh_played"):
        del game.laugh_played
