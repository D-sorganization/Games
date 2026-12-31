"""Shared end-of-sector report and input targets for solo and squad runs."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame as pg

from . import armory, crew, squad
from .chart import ZONES
from .constants import WEAPONS
from .design import (
    AMBER,
    CORAL,
    FAINT,
    ICE,
    INK,
    MILK,
    SKY,
    TRACK,
    glass,
    keycap,
    shape,
    strip,
    text,
)
from .firelight import glow

if TYPE_CHECKING:
    from .game import Game

PLAY = pg.Rect(64, 590, 359, 69)
MENU = pg.Rect(439, 590, 225, 69)
SUMMARY = pg.Rect(64, 317, 600, 184)
DETAIL = pg.Rect(741, 55, 475, 605)


def duration(seconds: float) -> str:
    """Round once so a split at a minute or hour never displays 60 seconds."""
    whole, tenth = divmod(round(10 * max(0.0, seconds)), 10)
    minutes, s = divmod(whole, 60)
    hours, m = divmod(minutes, 60)
    return (f"{hours}:{m:02}" if hours else str(m)) + f":{s:02}.{tenth}"


def event_key(event: pg.event.Event) -> int | None:
    """Use the same rectangles for drawing and clicking."""
    if event.type == pg.KEYDOWN:
        return int(event.key)
    if event.type == pg.MOUSEBUTTONDOWN and getattr(event, "button", 0) == 1:
        if PLAY.collidepoint(event.pos):
            return pg.K_RETURN
        if MENU.collidepoint(event.pos):
            return pg.K_ESCAPE
    return None


def _standings(game: Game) -> None:
    s = game.screen
    glass(s, DETAIL)
    text(s, "Squad standings", 771, 99, 36, MILK, bold=True)
    text(s, "KILLS", 1180, 101, 17, AMBER, bold=True, align="right")
    best = max(1, max(game.tally.values()))
    for i, name in enumerate(squad.ranking(game)):
        y = 155 + i * 50
        selected = name == game.hero
        color = ICE if selected else MILK
        if selected:
            pg.draw.rect(s, "#10404a", (753, y - 24, 439, 48), border_radius=4)
        text(s, f"{i + 1:02}", 772, y, 17, AMBER if not i else FAINT, bold=True)
        portrait = crew.sprite(name, 0, 38)
        s.blit(portrait, portrait.get_rect(center=(826, y)))
        text(s, name, 859, y, 21, color, width=111)
        kills = game.tally[name]
        strip(s, pg.Rect(984, y - 3, 130, 6), kills / best, ICE if selected else SKY)
        text(s, str(kills), 1180, y, 24, color, bold=True, align="right", width=52)


def _kit(game: Game) -> None:
    s = game.screen
    glass(s, DETAIL)
    text(s, "RUNNER", 775, 92, 17, ICE, bold=True)
    hero = game.hero
    face = crew.sprite(hero, 0, 116)
    s.blit(face, face.get_rect(center=(839, 177)))
    text(s, hero, 926, 160, 44, MILK, bold=True, width=255)
    text(s, crew.ROLES[crew.NAMES.index(hero)], 927, 201, 21, FAINT, width=255)
    pg.draw.line(s, TRACK, (775, 257), (1181, 257))
    text(s, "EQUIPPED", 775, 291, 17, AMBER, bold=True)
    weapon = game.player.current_weapon
    text(s, WEAPONS[weapon]["name"], 775, 334, 39, MILK, bold=True, width=409)
    x, y = DETAIL.centerx, 484
    light = glow((11, 49, 76), 160)
    s.blit(light, (x - 160, y - 160), special_flags=pg.BLEND_RGB_ADD)
    for radius in (99, 111):
        pg.draw.circle(s, TRACK, (x, y), radius, 1)
    gun = armory.receiver(weapon, 348)
    offset = round(3 * math.sin(pg.time.get_ticks() * 0.002))
    s.blit(gun, gun.get_rect(center=(x, y + offset)))
    text(
        s,
        f"{len(game.unlocked_weapons):02} / {len(WEAPONS)} WEAPONS",
        x,
        622,
        19,
        SKY,
        bold=True,
        align="center",
    )


def _stats(game: Game, cleared: bool) -> None:
    screen = game.screen
    split = game.level_times[-1] if game.level_times else 0.0
    rows = (
        ("SECTOR TIME", duration(split)),
        ("RUN TIME", duration(sum(game.level_times))),
        ("KILLS", str(game.kills)),
    )
    glass(screen, SUMMARY, ICE if cleared else CORAL)
    for i, (label, value) in enumerate(rows):
        x = 98 + 201 * i
        text(screen, label, x, 359, 18, FAINT, bold=True)
        text(screen, value, x, 405, 41, MILK, bold=True, width=166)
    pg.draw.line(screen, TRACK, (96, 443), (630, 443))
    text(screen, "SECTORS CLEARED", 97, 470, 17, SKY, bold=True)
    text(
        screen,
        str(max(0, len(game.level_times) - int(not cleared))),
        630,
        470,
        24,
        MILK,
        bold=True,
        align="right",
    )


def _controls(game: Game, cleared: bool) -> None:
    screen = game.screen
    mouse = pg.mouse.get_pos()
    following = game.level + 1 if cleared else game.selected_start_level
    destination = ZONES[(following - 1) % len(ZONES)]
    text(
        screen,
        "NEXT SECTOR" if cleared else "RESTART FROM",
        65,
        548,
        18,
        FAINT,
        bold=True,
    )
    text(
        screen,
        f"{following:02}    /    {destination}",
        210,
        548,
        25,
        MILK,
        bold=True,
        width=451,
    )
    pg.draw.polygon(screen, MILK if PLAY.collidepoint(mouse) else ICE, shape(PLAY))
    keycap(screen, "Enter", 86, 624, 66)
    text(screen, "Next sector" if cleared else "New run", 171, 625, 28, INK, bold=True)
    pg.draw.lines(screen, INK, False, [(382, 615), (393, 625), (382, 635)], 3)
    glass(screen, MENU, SKY)
    keycap(screen, "Esc", 460, 624, 45, FAINT)
    text(
        screen,
        "Main menu",
        520,
        625,
        24,
        ICE if MENU.collidepoint(mouse) else MILK,
        bold=True,
    )


def draw(game: Game, cleared: bool) -> None:
    """Show actual mission results without changing the next level's random seed."""
    from .transit import vista

    screen = game.screen
    screen.blit(vista(game.level), (0, 0))
    accent = ICE if cleared else CORAL
    text(
        screen,
        game.edition.title + "     /     MISSION REPORT",
        66,
        71,
        21,
        accent,
        bold=True,
    )
    pg.draw.line(screen, accent, (66, 103), (175, 103), 3)
    text(
        screen,
        "Sector clear" if cleared else "Run ended",
        58,
        181,
        99,
        MILK,
        bold=True,
        width=612,
    )
    zone = ZONES[(game.level - 1) % len(ZONES)]
    text(
        screen,
        f"{game.level:02}    /    {zone}",
        66,
        255,
        37,
        accent,
        bold=True,
        width=585,
    )
    _stats(game, cleared)
    if game.squad_mode:
        _standings(game)
    else:
        _kit(game)
    _controls(game, cleared)
    pg.display.flip()
