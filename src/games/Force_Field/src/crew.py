"""Character selection, animated strides and victory lines shared by both editions."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from .breach import HEIGHT, WIDTH, art

if TYPE_CHECKING:
    from .game import Game

NAMES = ("Claire", "Jasper", "Jens", "Dieter", "William")
ROLES = ("Mechanic", "Explorer", "Strategist", "Cat wrangler", "Tiny tornado")
LINES = (("bay_bee", "bay bee"), ("wee_oh", "wee oh wee oh wee oh"))


def card(index: int) -> pg.Rect:
    if not 0 <= index < len(NAMES):
        raise ValueError("Unknown crew member")
    return pg.Rect(WIDTH // 2 - 480 + index * 193, 512, 187, 78)


def choose(game: Game, pos: tuple[int, int]) -> bool:
    for i, name in enumerate(NAMES):
        if card(i).collidepoint(pos):
            game.hero = name
            return True
    return False


@lru_cache(maxsize=48)
def sprite(name: str, frame: int, height: int) -> pg.Surface:
    """Read a face or a back-facing stride from the bundled four-column sheets."""
    if name not in NAMES or not 0 <= frame < 4 or height <= 0:
        raise ValueError("Invalid crew sprite")
    if name == "Claire":
        sheet = art("scouts")
        region = sheet.subsurface(6, 942, 302, 302)
    else:
        sheet = art("crew")
        row = NAMES.index(name) - 1
        edges = (0, 316, 626, 944, 1254)
        region = sheet.subsurface(
            frame * 313, edges[row], 313, edges[row + 1] - edges[row]
        )
        if frame == 0:
            region = region.subsurface(70, 0, 178, 178)
    return pg.transform.smoothscale(region, (height, height))


def roster(game: Game) -> None:
    from .breach_ui import AMBER, DARK, ICE, WHITE, label

    mouse = pg.mouse.get_pos()
    for i, name in enumerate(NAMES):
        box = card(i)
        chosen = game.hero == name
        pg.draw.rect(game.screen, "#13404c" if chosen else DARK, box, border_radius=8)
        face = sprite(name, 0, 68)
        game.screen.blit(face, (box.x + 5, box.y + 5))
        label(game.screen, name, (box.x + 78, box.y + 16), (28, WHITE))
        label(game.screen, ROLES[i], (box.x + 78, box.y + 44), (19, ICE))
        if chosen or box.collidepoint(mouse):
            pg.draw.rect(game.screen, ICE if chosen else AMBER, box, 3, border_radius=8)
    label(game.screen, "C   /   Change character", (WIDTH // 2 - 95, 682), (21, WHITE))


def stride(hero: str, phase: float) -> tuple[int, int]:
    """William toddles with short steps and a wider side-to-side weight shift."""
    toddler = hero == "William"
    beat = phase * (3.2 if toddler else 2)
    return (1, 2, 1, 3)[int(beat * 2 / math.pi) % 4], round(
        math.sin(beat) * (14 if toddler else 4)
    )


def actor(game: Game) -> tuple[pg.Surface, int]:
    p = game.player
    hero = game.hero
    step, sway = stride(hero, p.bob_phase) if p.is_moving else (1, 0)
    height = {"Jasper": 345, "Jens": 407, "William": 245}.get(hero, 434)
    if p.crouched:
        height = round(height * 0.76)
    return sprite(hero, 2 if p.elevation else step, height), sway


def badge(game: Game) -> None:
    if game.paused or getattr(game, "hero", None) not in NAMES:
        return
    from .breach_ui import DARK, WHITE, label

    y = HEIGHT - 150
    pg.draw.rect(game.screen, DARK, (WIDTH - 187, y, 165, 50), border_radius=6)
    game.screen.blit(sprite(game.hero, 0, 46), (WIDTH - 185, y + 2))
    label(game.screen, game.hero, (WIDTH - 131, y + 15), (26, WHITE))


def celebrate(game: Game) -> None:
    if game.voice_ticks > 0:
        game.voice_ticks -= 1
        return
    if game.hero != "William" or game.kills <= game.announced:
        return
    # A volley may take out several enemies on the same tick. Avoid stacking voices.
    sound, text = LINES[game.announced % 2]
    game.announced += 1
    game.voice_ticks = 100 if sound == "bay_bee" else 174
    game.sound_manager.play_sound(sound)
    game.add_message(text, (255, 207, 95))
