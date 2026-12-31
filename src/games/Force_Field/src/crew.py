"""Character selection, animated strides and victory lines shared by both editions."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from . import rig
from .breach import WIDTH

if TYPE_CHECKING:
    from .game import Game

NAMES = tuple(rig.HEIGHTS)
ROLES = (
    "Mechanic",
    "Explorer",
    "Strategist",
    "Cat wrangler",
    "Tiny tornado",
    "Rainbow ranger",
    "Field engineer",
    "Cookie captain",
    "Star scout",
    "Cyborg",
)
LINES = (("bay_bee", "bay bee"), ("wee_oh", "wee oh wee oh wee oh"))


def card(index: int) -> pg.Rect:
    if not 0 <= index < len(NAMES):
        raise ValueError("Unknown crew member")
    width = 1240 // len(NAMES)
    return pg.Rect(
        WIDTH // 2 - width * len(NAMES) // 2 + index * width + 2, 512, width - 4, 78
    )


def choose(game: Game, pos: tuple[int, int]) -> bool:
    for i, name in enumerate(NAMES):
        if card(i).collidepoint(pos):
            game.hero = name
            return True
    return False


@lru_cache(maxsize=48)
def sprite(name: str, frame: int, height: int) -> pg.Surface:
    """Read a face or a back-facing stride from the bundled four-column sheets."""
    if name not in NAMES or not 0 <= frame < 12 or height <= 0:
        raise ValueError("Invalid crew sprite")
    region = rig.frame(name, frame)
    if frame == 0:
        region = region.subsurface(0, 0, region.get_width(), min(region.get_size()))
    width = max(1, round(region.get_width() * height / region.get_height()))
    return pg.transform.smoothscale(region, (width, height))


def roster(game: Game) -> None:
    from .breach_ui import AMBER, DARK, ICE, WHITE, font

    mouse = pg.mouse.get_pos()
    for i, name in enumerate(NAMES):
        box = card(i)
        chosen = game.hero == name
        pg.draw.rect(game.screen, "#13404c" if chosen else DARK, box, border_radius=8)
        face = sprite(name, 0, 48)
        game.screen.blit(face, face.get_rect(midtop=(box.centerx, box.y + 3)))
        title = font(24).render(name, True, ICE if chosen else WHITE)
        game.screen.blit(title, title.get_rect(midtop=(box.centerx, box.y + 54)))
        if chosen or box.collidepoint(mouse):
            pg.draw.rect(game.screen, ICE if chosen else AMBER, box, 3, border_radius=8)
    pg.draw.rect(game.screen, DARK, (160, 676, 960, 29), border_radius=5)
    role = ROLES[NAMES.index(game.hero)]
    hint = font(21).render(
        f"C / RB    Change crew     •     {game.hero}    /    {role}", True, WHITE
    )
    game.screen.blit(hint, hint.get_rect(midtop=(WIDTH // 2 - 48, 682)))


# Visual cadence and weight shift only. Every leader shares the same movement speed.
GAITS = {
    "William": (3.2, 14),
    "Claire": (2.85, 9),
    "Ezri": (3.0, 8),
    "Opa": (1.8, 6),
    "Oma": (1.72, 7),
    "Zac": (2.16, 3),
}


def stride(hero: str, phase: float) -> tuple[int, int]:
    speed, sway = GAITS.get(hero, (2.0, 4))
    beat = phase * speed
    return (1, 2, 1, 3)[int(beat * 2 / math.pi) % 4], round(math.sin(beat) * sway)


def actor(game: Game) -> tuple[pg.Surface, int, rig.Mount]:
    p = game.player
    hero = game.hero
    step, sway = stride(hero, p.bob_phase) if p.is_moving else (1, 0)
    pose = rig.select(p)
    if pose != "stride":
        step = rig.CELLS[pose]
    body = (
        rig.braced(hero, step)
        if p.alive
        else sprite(hero, step, rig.dimensions(hero, pose)[1])
    )
    return body, sway, rig.mount(hero, pose, p.current_weapon, step)


def celebrate(game: Game) -> None:
    if game.voice_ticks > 0:
        game.voice_ticks -= 1
        return
    if game.hero != "William" or game.kills <= game.announced:
        return
    # A volley may take out several enemies on the same tick. Avoid stacking voices.
    sound, text = LINES[game.announced % 2]
    game.announced = game.kills
    game.voice_ticks = 100 if sound == "bay_bee" else 174
    game.sound_manager.play_sound(sound)
    game.add_message(text, (255, 207, 95))
