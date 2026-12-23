"""State- and screen-level flow handlers for Force Field."""

from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING

import pygame

from games.shared.constants import DIFFICULTIES, MAP_SIZES, GameState

from . import breach_ui, devices, outfitter
from . import constants as C  # noqa: N812

if TYPE_CHECKING:
    from .game import Game


MAP_SELECT_ROW_HEIGHT = 50
MAP_SELECT_TOP = 150 - MAP_SELECT_ROW_HEIGHT // 2
MAP_SELECT_ROWS = 4
KEY_CONFIG_START_Y = 78
KEY_CONFIG_ROW_HEIGHT = 27
KEY_CONFIG_COLUMN_LIMIT = 21
KEY_CONFIG_BIND_WIDTH = 340
KEY_CONFIG_BIND_HEIGHT = 26
BACK_BUTTON_WIDTH = 100
BACK_BUTTON_HEIGHT = 40
BACK_BUTTON_BOTTOM_OFFSET = 80
INTRO_PHASE_DURATION_MS = 3000
INTRO_SLIDE_DURATIONS_MS = (8000, 10000, 4000, 4000)


def menu_events(game: Game | None = None) -> Iterator[pygame.event.Event]:
    """Translate the pad hat and face buttons into normal menu actions."""
    for event in (devices.events(game) if game is not None else pygame.event.get()):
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
                1: pygame.K_ESCAPE,
                2: pygame.K_SPACE,
                3: pygame.K_TAB,
                4: pygame.K_s,
                5: pygame.K_c,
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
            elif event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_TAB):
                game.enhanced = not game.enhanced
            elif event.key == pygame.K_ESCAPE:
                game.running = False
        elif event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            for index in range(len(breach_ui.CHOICES)):
                if breach_ui.button(index).collidepoint(event.pos):
                    game.enhanced = index == 0
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        game.state = GameState.MAP_SELECT
                        return


def handle_map_select_events(game: Game) -> None:
    """Handle selection changes and launch actions on the setup screen."""
    game.ui_renderer.update_start_button(pygame.mouse.get_pos())
    for event in menu_events(game):
        if event.type == pygame.QUIT:
            game.running = False
        elif event.type == pygame.KEYDOWN:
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
    for event in menu_events(game):
        if event.type == pygame.QUIT:
            game.running = False
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                game.level += 1
                game.start_level()
                game.state = GameState.PLAYING
                return
            elif event.key == pygame.K_ESCAPE:
                game.state = GameState.MENU


def handle_game_over_events(game: Game) -> None:
    """Handle restart and exit actions after the player dies."""
    game.game_over_timer += 1
    if game.game_over_timer == 120:
        game.sound_manager.play_sound("game_over2")
    for event in menu_events(game):
        if event.type == pygame.QUIT:
            game.running = False
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                game.start_game()
                game.state = GameState.PLAYING
                return
            elif event.key == pygame.K_ESCAPE:
                game.state = GameState.MENU


def handle_key_config_events(game: Game) -> None:
    """Handle key-binding selection and reassignment input."""
    for event in menu_events(game):
        if event.type == pygame.QUIT:
            game.running = False
        elif event.type == pygame.KEYDOWN:
            actions = sorted(game.input_manager.bindings)
            if game.binding_action:
                if event.key != pygame.K_ESCAPE:
                    game.input_manager.bind_key(game.binding_action, event.key)
                game.binding_action = None
            elif event.key == pygame.K_RETURN:
                game.binding_action = actions[game.binding_index]
            elif event.key in (
                pygame.K_DOWN,
                pygame.K_UP,
                pygame.K_LEFT,
                pygame.K_RIGHT,
            ):
                step = {
                    pygame.K_DOWN: 1,
                    pygame.K_UP: -1,
                    pygame.K_LEFT: -KEY_CONFIG_COLUMN_LIMIT,
                    pygame.K_RIGHT: KEY_CONFIG_COLUMN_LIMIT,
                }[event.key]
                game.binding_index = (game.binding_index + step) % len(actions)
            elif event.key == pygame.K_ESCAPE:
                game.state = GameState.PLAYING if game.paused else GameState.MENU
        elif event.type == pygame.MOUSEBUTTONDOWN and not game.binding_action:
            if _select_key_binding(game, event.pos):
                return
            if _clicks_back_button(event.pos):
                game.state = GameState.PLAYING if game.paused else GameState.MENU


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


def _select_key_binding(game: Game, mouse_pos: tuple[int, int]) -> bool:
    """Select a key binding slot when the user clicks its row."""
    for action, rect in _binding_rects(game.input_manager.bindings).items():
        if rect.collidepoint(mouse_pos):
            game.binding_action = action
            return True
    return False


def _binding_rects(bindings: dict[str, int]) -> dict[str, pygame.Rect]:
    """Build the click targets for each key-binding row."""
    column_x = (C.SCREEN_WIDTH // 4, C.SCREEN_WIDTH * 3 // 4)
    rects: dict[str, pygame.Rect] = {}
    for index, action in enumerate(sorted(bindings.keys())):
        column = 0 if index < KEY_CONFIG_COLUMN_LIMIT else 1
        row = (
            index
            if index < KEY_CONFIG_COLUMN_LIMIT
            else index - KEY_CONFIG_COLUMN_LIMIT
        )
        rects[action] = pygame.Rect(
            column_x[column] - KEY_CONFIG_BIND_WIDTH // 2,
            KEY_CONFIG_START_Y + row * KEY_CONFIG_ROW_HEIGHT,
            KEY_CONFIG_BIND_WIDTH,
            KEY_CONFIG_BIND_HEIGHT,
        )
    return rects


def _clicks_back_button(mouse_pos: tuple[int, int]) -> bool:
    """Return whether the back button was clicked."""
    center_x = C.SCREEN_WIDTH // 2 - 50
    top_y = C.SCREEN_HEIGHT - BACK_BUTTON_BOTTOM_OFFSET
    return pygame.Rect(
        center_x,
        top_y,
        BACK_BUTTON_WIDTH,
        BACK_BUTTON_HEIGHT,
    ).collidepoint(mouse_pos)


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
