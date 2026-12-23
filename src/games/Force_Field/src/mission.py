"""Containment story and mission displays. All geometry uses the native frame."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame as pg

from .breach_ui import AMBER, DARK, ICE, WHITE, backdrop, font, label
from .screen_flow import MAP_SELECT_ROW_HEIGHT, MAP_SELECT_TOP

if TYPE_CHECKING:
    from .game import Game
    from .ui_renderer import UIRenderer


def center(screen: pg.Surface, text: str, y: int, style: tuple[int, str]) -> None:
    size, color = style
    glyph = font(size).render(text, True, color)
    screen.blit(glyph, glyph.get_rect(center=(screen.get_width() // 2, y)))


def briefing(renderer: UIRenderer, phase: int, step: int, elapsed: int) -> None:
    """Keep the original production credits, fish clip and four timed slides."""
    if min(phase, step, elapsed) < 0:
        raise ValueError("Negative intro position")
    screen = renderer.screen
    backdrop(screen)
    shade = renderer.overlay_surface
    shade.fill((3, 10, 23, 174))
    screen.blit(shade, (0, 0))
    label(
        screen,
        "F F    /    C O N T A I N M E N T     D I V I S I O N",
        (40, 32),
        (19, ICE),
    )
    label(
        screen,
        "SPACE    Skip",
        (screen.get_width() - 165, screen.get_height() - 50),
        (22, WHITE),
    )
    if phase == 0:
        center(
            screen,
            renderer.INTRO_PRODUCTION_TEXT,
            screen.get_height() // 2,
            (68, WHITE),
        )
    elif phase == 1:
        center(screen, renderer.INTRO_SUBTITLE, 76, (23, WHITE))
        center(screen, renderer.INTRO_TITLE, 116, (58, ICE))
        renderer.show_intro_media()
    else:
        story(renderer, step, elapsed)
    pg.display.flip()


def story(renderer: UIRenderer, step: int, elapsed: int) -> None:
    slides = renderer.story_cards()
    if step >= len(slides):
        return
    card = slides[step]
    screen = renderer.screen
    if "lines" in card:
        for i, line in enumerate(card["lines"]):
            if elapsed >= i * 1350:
                center(screen, line, 188 + i * 55, (39, AMBER if i == 4 else WHITE))
    elif "text2" in card:
        center(screen, card["text"], 235, (44, WHITE))
        center(screen, card["text2"], 311, (103, ICE))
    else:
        center(screen, card["text"], 282, (82, WHITE if step == 3 else AMBER))
        center(screen, card.get("sub", ""), 347, (33, ICE))
    length = int(768 * min(1, elapsed / card["duration"]))
    pg.draw.rect(
        screen,
        ICE,
        (screen.get_width() // 2 - 384, screen.get_height() - 96, length, 3),
    )


def setup(game: Game) -> None:
    """Mission rows use the same geometry as the keyboard and mouse handlers."""
    screen = game.screen
    backdrop(screen)
    pg.draw.rect(screen, DARK, (225, 24, 574, 552))
    label(screen, "BREACH    /    01", (262, 49), (20, ICE))
    label(screen, "Mission setup", (260, 73), (51, WHITE))
    settings = [
        ("Arena size", str(game.selected_map_size)),
        ("Difficulty", game.selected_difficulty),
        ("Starting sector", str(game.selected_start_level)),
        ("Lives", str(game.selected_lives)),
    ]
    for row, (name, value) in enumerate(settings):
        y = MAP_SELECT_TOP + row * MAP_SELECT_ROW_HEIGHT
        rect = pg.Rect(screen.get_width() // 2 - 250, y, 500, 46)
        hover = rect.collidepoint(pg.mouse.get_pos())
        active = row == game.setup_row
        pg.draw.rect(screen, "#153c52" if active or hover else "#0d2236", rect)
        if active:
            pg.draw.rect(screen, ICE, (262, y, 4, 46))
        label(screen, name, (280, y + 13), (28, WHITE))
        label(screen, value, (564, y + 13), (28, ICE))
        label(screen, ">", (733, y + 13), (27, ICE))
    hints(game)


def hints(game: Game) -> None:
    screen = game.screen
    label(
        screen,
        "Arrows   Adjust      L   Load sector      Esc   Back",
        (268, 340),
        (22, AMBER),
    )
    label(screen, game.checkpoint_status, (671, 340), (21, ICE))
    label(
        screen, "Eliminate the hostiles and enter the portal.", (268, 381), (26, WHITE)
    )
    label(
        screen,
        "WASD   Move      E   Dash      Shift   Sprint      Space   Shield",
        (268, 421),
        (21, WHITE),
    )
    label(
        screen,
        "Mouse   Aim & fire      Wheel   Switch      R   Reload      Z   Zoom",
        (268, 447),
        (21, WHITE),
    )
    ready = pg.Rect(screen.get_width() // 2 - 250, screen.get_height() - 120, 500, 70)
    pg.draw.rect(
        screen, WHITE if ready.collidepoint(pg.mouse.get_pos()) else ICE, ready
    )
    center(screen, "ENTER    /    Deploy", ready.centery, (34, DARK))
    pg.display.flip()


def results(game: Game, cleared: bool) -> None:
    screen = game.screen
    backdrop(screen)
    label(screen, f"SECTOR   {game.level:02}", (60, 102), (30, ICE))
    label(screen, "CLEARED" if cleared else "SYSTEM DOWN", (57, 155), (72, WHITE))
    label(
        screen,
        f"{game.kills} kills    /    {sum(game.level_times):.1f} s",
        (60, 250),
        (34, AMBER),
    )
    next_step = "Next sector" if cleared else "Retry"
    label(screen, f"ENTER    {next_step}", (60, 397), (33, ICE))
    label(screen, "ESC    Main menu", (60, 451), (24, WHITE))
    pg.display.flip()
