"""Visual language shared by the field instruments and the ready room."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pygame as pg

ROOT = Path(__file__).resolve().parents[1] / "assets" / "fonts"
ICE = "#65ffea"
SKY = "#6ddaff"
MILK = "#f3faff"
FAINT = "#a7bfd1"
AMBER = "#ffbd60"
CORAL = "#ff7666"
INK = "#06111e"
TRACK = "#233b50"
FONT = ("BarlowSemiCondensed-SemiBold.ttf", "Rajdhani-Bold.ttf")


@lru_cache(maxsize=44)
def font(size: int, bold: bool = False) -> pg.font.Font:
    """Use packaged OFL faces, independent of installed system fonts."""
    return pg.font.Font(ROOT / FONT[int(bold)], size)


@lru_cache(maxsize=450)
def glyph(value: str, size: int, color: str, bold: bool) -> pg.Surface:
    """Keep bounded, reusable text textures for static headings and counters."""
    return font(size, bold).render(value, True, color)


def text(
    screen: pg.Surface,
    value: str,
    x: int,
    y: int,
    size: int = 16,
    color: str = MILK,
    *,
    bold: bool = False,
    align: str = "left",
    width: int = 0,
) -> pg.Rect:
    """Typeset on a vertical centreline, shrinking long custom key names to fit."""
    image = glyph(value, size, color, bold)
    if width and image.get_width() > width:
        image = pg.transform.smoothscale(image, (width, image.get_height()))
    rect = image.get_rect(centery=y)
    if align == "left":
        rect.left = x
    elif align == "right":
        rect.right = x
    else:
        rect.centerx = x
    return screen.blit(image, rect)


def shape(rect: pg.Rect, cut: int = 10) -> list[tuple[int, int]]:
    """Chamfer the outer points without crossing the given bounds."""
    x, y, r, b = rect.left, rect.top, rect.right - 1, rect.bottom - 1
    return [(x, y + cut), (x + cut, y), (r, y), (r, b - cut), (r - cut, b), (x, b)]


@lru_cache(maxsize=36)
def _glass(size: tuple[int, int], accent: str) -> pg.Surface:
    """Translucent instrument body with a fine upper reflection."""
    w, h = size
    face = pg.Surface((w, h), pg.SRCALPHA)
    polygon = shape(face.get_rect())
    pg.draw.polygon(face, (4, 14, 27, 234), polygon)
    for y in range(2, min(h - 12, 44)):
        pg.draw.line(face, (11, 31, 49, 235 - y // 4), (max(1, 12 - y), y), (w - 3, y))
    pg.draw.lines(face, "#4c6c82", True, polygon, 1)
    pg.draw.lines(
        face, accent, False, [(1, 20), (1, 10), (10, 1), (min(w - 4, 52), 1)], 2
    )
    for i in range(3):
        x = w - 19 - 6 * i
        pg.draw.line(face, "#426377", (x, h - 5), (x + 3, h - 9), 2)
    return face


def glass(screen: pg.Surface, rect: pg.Rect, accent: str = ICE) -> None:
    """Place a compact instrument body at its authored size."""
    screen.blit(_glass(rect.size, accent), rect)


def strip(
    screen: pg.Surface, rect: pg.Rect, ratio: float, color: str, segments: int = 1
) -> None:
    """Bounded charge strip, with cuts placed independently of the fill amount."""
    pg.draw.rect(screen, TRACK, rect)
    amount = int(rect.w * max(0, min(1, ratio)) + 0.5)
    if amount:
        pg.draw.rect(screen, color, (rect.x, rect.y, amount, rect.h))
        if rect.h >= 5:
            pg.draw.line(
                screen,
                MILK,
                (rect.x + amount - 1, rect.y),
                (rect.x + amount - 1, rect.bottom - 1),
            )
    for i in range(1, segments):
        pg.draw.rect(
            screen, INK, (rect.x + round(rect.w * i / segments), rect.y, 2, rect.h)
        )


def keycap(
    screen: pg.Surface, key: str, x: int, y: int, width: int = 28, color: str = ICE
) -> None:
    """Draw remapped controls in the same space as single-key defaults."""
    bounds = pg.Rect(x, y - 11, width, 22)
    pg.draw.rect(screen, "#152f43", bounds, border_radius=4)
    pg.draw.rect(screen, "#426379", bounds, 1, 4)
    text(
        screen,
        key.upper(),
        bounds.centerx,
        y,
        15,
        color,
        bold=True,
        align="center",
        width=width - 6,
    )
