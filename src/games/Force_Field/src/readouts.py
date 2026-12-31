"""Bounded visor notices, independent of the simulation's floating text timers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import pygame as pg

from .design import AMBER, CORAL, ICE, INK, MILK, glyph, shape, text

if TYPE_CHECKING:
    from .game import Game


@dataclass
class Readout:
    """One combined damage amount, a streak and the three latest unique notices."""

    total: int = 0
    critical: bool = False
    remaining: int = 0
    combo: str = ""
    notices: list[dict[str, Any]] = field(default_factory=list)


def collect(entries: list[dict[str, Any]]) -> Readout:
    """Batch pellets and repeated pickups without changing any game messages."""
    view = Readout()
    seen: set[str] = set()
    for entry in reversed(entries):
        item = str(entry["text"])
        if not item or entry["timer"] <= 0:
            continue
        if entry.get("size") == "large":
            view.combo = view.combo or item
        elif item.rstrip("!").isdecimal():
            view.total += int(item.rstrip("!"))
            view.critical |= item.endswith("!")
            view.remaining = max(entry["timer"], view.remaining)
        elif len(view.notices) < 3 and item not in seen:
            seen.add(item)
            view.notices.append(entry)
    return view


def draw(game: Game) -> None:
    """Keep crosshairs, squad standings, guardian cues and both hand panels clear."""
    if not game.damage_texts or game.paused:
        return
    from .motion import reduced

    screen = game.screen
    view = collect(game.damage_texts)
    if view.combo:
        w = min(450, glyph(view.combo, 24, AMBER, True).get_width() + 62)
        box = pg.Rect(640 - w // 2, 154, w, 36)
        pg.draw.polygon(screen, INK, shape(box, 7))
        pg.draw.line(screen, AMBER, (box.x + 14, 154), (box.right - 2, 154), 2)
        text(
            screen,
            view.combo,
            640,
            172,
            24,
            AMBER,
            bold=True,
            align="center",
            width=w - 32,
        )
    if view.total:
        value = f"{view.total}" + ("!" if view.critical else "")
        color = CORAL if view.critical else MILK
        rise = 0 if reduced(game) else min(22, max(0, 60 - view.remaining) // 2)
        x, y = 702, 306 - rise
        for dx, dy in ((0, 2), (-2, 0), (2, 0), (0, -2)):
            text(screen, value, x + dx, y + dy, 29, INK, bold=True, width=111)
        text(screen, value, x, y, 29, color, bold=True, width=111)
    for row, entry in enumerate(view.notices):
        label = str(entry["text"])
        w = min(318, glyph(label, 19, MILK, False).get_width() + 38)
        box = pg.Rect(1259 - w, 198 + row * 37, w, 31)
        pg.draw.polygon(screen, INK, shape(box, 5))
        pg.draw.line(
            screen,
            entry.get("color", ICE),
            box.topright,
            (box.right, box.bottom - 7),
            3,
        )
        text(
            screen,
            label,
            box.right - 14,
            box.centery,
            19,
            MILK,
            align="right",
            width=w - 27,
        )
