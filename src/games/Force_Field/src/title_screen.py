"""Animated title mark and edition selector."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from . import breach_ui
from .design import (
    AMBER,
    FAINT,
    FONT,
    ICE,
    INK,
    MILK,
    ROOT,
    SKY,
    glass,
    keycap,
    shape,
    text,
)
from .edition import Edition

if TYPE_CHECKING:
    from .game import Game


@lru_cache(maxsize=1)
def _wordmark() -> pg.Surface:
    """Build an italic logotype with a bright lower edge and twin velocity cuts."""
    face = pg.font.Font(ROOT / FONT[1], 135)
    face.set_italic(True)
    result = pg.Surface((501, 198), pg.SRCALPHA)
    for i, (line, tint) in enumerate((("FORCE", MILK), ("FIELD", ICE))):
        top = i * 88
        letters = face.render(line, True, tint)
        body = letters.subsurface(letters.get_bounding_rect())
        width = 399 if not i else 323
        resized = pg.transform.smoothscale(body, (width, 81))
        result.blit(resized, (3, top + 4))
        for offset in (15, 26):
            pg.draw.line(result, (0, 0, 0, 0), (0, top + offset), (24, top + offset), 2)
    for i in range(3):
        x = 336 + 22 * i
        pg.draw.polygon(
            result,
            ICE if i == 0 else SKY if i == 1 else "#26768a",
            [(x, 173), (x + 16, 173), (x + 34, 92), (x + 18, 92)],
        )
    return result


def _icon(screen: pg.Surface, index: int, center: tuple[int, int], color: str) -> None:
    """Distinguish the model, flat and height-field choices by shape."""
    x, y = center
    if index == 0:
        pg.draw.lines(
            screen,
            color,
            True,
            [
                (x, y - 14),
                (x + 13, y - 7),
                (x + 13, y + 7),
                (x, y + 14),
                (x - 13, y + 7),
                (x - 13, y - 7),
            ],
            2,
        )
        pg.draw.lines(
            screen, color, False, [(x - 13, y - 7), (x, y), (x + 13, y - 7)], 2
        )
        pg.draw.line(screen, color, (x, y), (x, y + 14), 2)
    elif index == 1:
        for i, h in enumerate((8, 11, 15, 11, 8)):
            pg.draw.rect(screen, color, (x - 13 + i * 6, y - h, 4, 2 * h))
    else:
        for i in (0, 6, 12):
            pg.draw.lines(
                screen,
                color,
                False,
                [(x - 14, y - 7 + i), (x, y + 1 + i), (x + 14, y - 7 + i)],
                2,
            )
        pg.draw.lines(
            screen, color, False, [(x - 14, y - 7), (x, y - 15), (x + 14, y - 7)], 2
        )


def title(game: Game) -> None:
    """Choose an edition without leaving the keyboard, controller or mouse."""
    screen = game.screen
    breach_ui.backdrop(screen)
    pg.draw.line(screen, ICE, (63, 50), (89, 50), 2)
    text(screen, "A   J A S P E R   P R O D U C T I O N", 103, 50, 16, ICE, bold=True)
    screen.blit(_wordmark(), (59, 77))
    text(screen, "SELECT EDITION", 64, 296, 17, AMBER, bold=True)
    pg.draw.line(screen, "#406076", (204, 296), (516, 296))
    for i, edition in enumerate(Edition):
        active = game.edition is edition
        rect = breach_ui.button(i)
        if active:
            pg.draw.polygon(screen, ICE, shape(rect))
        else:
            glass(screen, rect, "#587588")
        ink = INK if active else MILK
        _icon(screen, i, (rect.left + 32, rect.centery), INK if active else SKY)
        text(screen, edition.title, rect.left + 66, rect.centery, 26, ink, bold=True)
        badge = ("3D MODELS", "ORIGINAL", "SPRITES")[i]
        text(
            screen,
            badge,
            rect.right - 42,
            rect.centery,
            15,
            INK if active else SKY,
            bold=True,
            align="right",
        )
        if active:
            dx = round(math.sin(pg.time.get_ticks() * 0.005) * 3)
            x, y = rect.right - 23 + dx, rect.centery
            pg.draw.lines(
                screen, INK, False, [(x - 4, y - 6), (x + 2, y), (x - 4, y + 6)], 3
            )
    if game.edition is Edition.TERRAIN:
        rect = breach_ui.scenery_button()
        glass(screen, rect, AMBER if rect.collidepoint(pg.mouse.get_pos()) else SKY)
        text(screen, "SCENERY", rect.x + 23, rect.centery, 16, FAINT, bold=True)
        if game.rich_terrain:
            kind = "FOUNDRY   /   GPU"
        else:
            kind = "FOUNDRY   /   CPU" if game.cpu_foundry else "STEPPED   /   CPU"
        text(
            screen,
            f"<     {kind}     >",
            rect.right - 20,
            rect.centery,
            17,
            ICE,
            bold=True,
            align="right",
        )
    if game.edition is not Edition.BREACH:
        rect = breach_ui.actors_button()
        glass(screen, rect, AMBER if rect.collidepoint(pg.mouse.get_pos()) else SKY)
        keycap(screen, "M", rect.left + 15, rect.centery, 26)
        text(screen, "ENEMY ART", rect.left + 53, rect.centery, 16, FAINT, bold=True)
        if game.animated_sprites:
            style = "8-WAY ANIMATED"
        else:
            style = "ILLUSTRATED" if game.edition is Edition.TERRAIN else "ORIGINAL"
        text(
            screen,
            f"<     {style}     >",
            rect.right - 20,
            rect.centery,
            17,
            ICE,
            bold=True,
            align="right",
        )
    keycap(screen, "ENTER", 64, 658, 62)
    text(screen, "Mission briefing", 138, 658, 19)
    keycap(screen, "ESC", 344, 658, 47, FAINT)
    text(screen, "Quit", 404, 658, 19, FAINT)
    pg.display.flip()
