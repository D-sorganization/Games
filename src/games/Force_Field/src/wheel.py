"""Remappable tap-to-cycle and hold-to-select weapon ring."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from . import constants as cfg
from .design import AMBER, FAINT, ICE, INK, MILK, TRACK, glass, shape, text

if TYPE_CHECKING:
    from .game import Game

HOLD = 190
PAGE = 8
CENTER = (640, 350)
RADIUS = 236


class Selector:
    """Transient input capture, with an explicit release or cancellation path."""

    def __init__(self) -> None:
        self.held_since = 0
        self.trigger: tuple[int, int] | None = None
        self.slots: list[str] = []
        self.index = 0
        self.pointer = (0.0, 0.0)
        self.open = False
        self.shown = False

    @property
    def current(self) -> str:
        return self.slots[self.index]

    @property
    def pages(self) -> int:
        return math.ceil(len(self.slots) / PAGE)

    def reset(self) -> None:
        """Drop any pending hold without confirming an old selection."""
        self.trigger = None
        self.open = False
        self.shown = False
        self.pointer = (0.0, 0.0)

    def start(self, game: Game, event: pg.event.Event) -> None:
        """Capture the actual key or logical button so bindings may be changed."""
        if self.trigger:
            return
        self.slots = [name for name in cfg.WEAPONS if name in game.unlocked_weapons]
        if not self.slots:
            return
        current = game.player.current_weapon
        self.index = self.slots.index(current) if current in self.slots else 0
        self.held_since = pg.time.get_ticks()
        if event.type == pg.KEYDOWN:
            self.trigger = (pg.KEYUP, event.key)
        else:
            self.trigger = (pg.JOYBUTTONUP, event.button)

    def update(self, game: Game) -> None:
        """Open on wall time, independently of the simulation tick count."""
        if self.trigger and pg.time.get_ticks() - self.held_since >= HOLD:
            self.open = True
        pad = game.joystick
        if (
            self.open
            and self.trigger
            and self.trigger[0] == pg.JOYBUTTONUP
            and pad
            and pad.get_numaxes() >= 2
        ):
            self._point(pad.get_axis(0) * 90, pad.get_axis(1) * 90)

    def finish(self, game: Game, *, commit: bool = False) -> None:
        """Exclude selection time from sector timing even on focus loss."""
        if self.shown:
            game.total_paused_time += max(
                0, pg.time.get_ticks() - self.held_since - HOLD
            )
        if commit:
            # A long cold frame can deliver a quick release after HOLD.
            # Treat it as a tap until a selection has actually been displayed.
            if not self.shown:
                self.index = (self.index + 1) % len(self.slots)
            game.switch_weapon_with_message(self.current)
        self.reset()

    def _point(self, x: float, y: float) -> None:
        if math.hypot(x, y) < 25:
            return
        start = self.index // PAGE * PAGE
        count = min(PAGE, len(self.slots) - start)
        angle = math.atan2(x, -y)
        self.index = start + round(angle * count / math.tau) % count

    def _move(self, horizontal: int, vertical: int) -> None:
        self.pointer = (0.0, 0.0)
        if horizontal:
            self.index = (self.index + horizontal) % len(self.slots)
        if vertical:
            page = (self.index // PAGE - vertical) % self.pages
            self.index = min(len(self.slots) - 1, page * PAGE + self.index % PAGE)

    def handle(self, game: Game, event: pg.event.Event) -> bool:
        """Consume selection events before any world action can fire."""
        if not self.trigger:
            return False
        kind = event.type
        if kind in (pg.QUIT, pg.WINDOWFOCUSLOST, pg.JOYDEVICEREMOVED):
            self.finish(game)
            return False
        if kind == self.trigger[0] and self.trigger[1] == getattr(
            event, "key", getattr(event, "button", None)
        ):
            self.finish(game, commit=True)
            return True
        if not self.open:
            return False
        if kind == pg.MOUSEMOTION:
            dx, dy = event.rel
            x, y = self.pointer[0] + dx, self.pointer[1] + dy
            scale = 105 / max(105.0, math.hypot(x, y))
            self.pointer = x * scale, y * scale
            self._point(*self.pointer)
        elif kind == pg.MOUSEWHEEL:
            self._move(0, event.y)
        elif kind == pg.JOYHATMOTION:
            self._move(*event.value)
        elif kind == pg.KEYDOWN:
            if event.key == pg.K_ESCAPE:
                self.finish(game)
            elif event.key == pg.K_RETURN:
                self.finish(game, commit=True)
            elif event.key in (pg.K_UP, pg.K_DOWN):
                self._move(0, 1 if event.key == pg.K_UP else -1)
            elif event.key in (pg.K_LEFT, pg.K_RIGHT):
                self._move(1 if event.key == pg.K_RIGHT else -1, 0)
        elif (
            kind == pg.MOUSEBUTTONDOWN
            and event.button == 3
            or kind == pg.JOYBUTTONDOWN
            and event.button == 1
        ):
            self.finish(game)
        return True

    def draw(self, game: Game) -> None:
        """Show only carried weapons. Keep all pages inside the safe area."""
        self.shown = True
        screen = game.screen
        screen.blit(_scrim(), (0, 0))
        page = self.index // PAGE
        group = self.slots[page * PAGE : (page + 1) * PAGE]
        from .armory import receiver
        from .outfitter import DETAILS

        for i, key in enumerate(group):
            angle = i * math.tau / len(group)
            u, v = math.sin(angle), -math.cos(angle)
            active = key == self.current
            rect = pg.Rect(0, 0, 164, 110)
            rect.center = round(CENTER[0] + u * RADIUS), round(CENTER[1] + v * RADIUS)
            glass(screen, rect, ICE if active else TRACK)
            if active:
                pg.draw.lines(screen, ICE, True, shape(rect), 3)
                pg.draw.line(
                    screen,
                    ICE,
                    (640 + u * 140, 350 + v * 140),
                    (640 + u * 159, 350 + v * 159),
                    4,
                )
            image = receiver(key, 111)
            screen.blit(image, image.get_rect(center=(rect.centerx, rect.centery - 10)))
            text(
                screen,
                cfg.WEAPONS[key]["name"].upper(),
                rect.centerx,
                rect.bottom - 17,
                16,
                ICE if active else MILK,
                bold=True,
                align="center",
                width=140,
            )
        text(screen, "ARSENAL", 640, 266, 15, AMBER, align="center", bold=True)
        text(
            screen,
            cfg.WEAPONS[self.current]["name"],
            640,
            304,
            31,
            ICE,
            align="center",
            bold=True,
            width=219,
        )
        for i, line in enumerate(DETAILS[self.current].split(". ")):
            text(
                screen,
                line.rstrip(".") + ".",
                640,
                345 + i * 22,
                16,
                MILK,
                align="center",
                width=245,
            )
        for i in range(self.pages):
            pg.draw.circle(
                screen,
                ICE if page == i else TRACK,
                (640 + round((i - (self.pages - 1) * 0.5) * 18), 409),
                5,
            )
        text(
            screen,
            f"PAGE   {page + 1} / {self.pages}",
            640,
            437,
            15,
            FAINT,
            bold=True,
            align="center",
        )
        text(
            screen,
            "Move to select       •       Scroll or D-pad for pages"
            "       •       Release to equip       •       Esc to cancel",
            640,
            681,
            18,
            MILK,
            align="center",
        )


@lru_cache(maxsize=1)
def _scrim() -> pg.Surface:
    """Dim the arena without reprocessing scene textures."""
    surface = pg.Surface((1280, 720), pg.SRCALPHA)
    surface.fill((2, 9, 20, 203))
    pg.draw.circle(surface, INK, CENTER, 137)
    for radius in (137, 139, 203, 265):
        pg.draw.circle(surface, TRACK, CENTER, radius, 1)
    return surface
