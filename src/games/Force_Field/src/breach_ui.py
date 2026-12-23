"""Breach front end and visor instruments."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from . import constants as cfg
from . import firelight
from .breach import HEIGHT, MODELS, WIDTH, art, model
from .ui_hud_views import render_messages, render_pause_overlay

if TYPE_CHECKING:
    from .game import Game

ICE = "#68f8ff"
WHITE = "#e6f6ff"
AMBER = "#ffae58"
DARK = "#061120"
CHOICES = ("BREACH", "CLASSIC")


@lru_cache(maxsize=12)
def font(size: int) -> pg.font.Font:
    face = pg.font.Font(None, size)
    face.set_italic(size >= 90)
    return face


def label(
    screen: pg.Surface, text: str, pos: tuple[int, int], style: tuple[int, str]
) -> None:
    size, color = style
    glyph = font(size).render(text, True, color)
    screen.blit(glyph, pos)


@lru_cache(maxsize=1)
def cover() -> pg.Surface:
    return pg.transform.smoothscale(art("salvage"), (WIDTH, HEIGHT)).convert()


def backdrop(screen: pg.Surface) -> None:
    screen.blit(cover(), (0, 0))
    ticks = pg.time.get_ticks()
    for i in range(60):
        x = (i * 163 + ticks // 30) % WIDTH
        y = (i * 37 - ticks // (6 + i % 12)) % HEIGHT
        pg.draw.line(screen, AMBER if i % 3 else ICE, (x, y), (x + 1, y - i % 4))


def button(index: int) -> pg.Rect:
    return pg.Rect(60, 345 + index * 64, 325, 54)


def title(game: Game) -> None:
    screen = game.screen
    backdrop(screen)
    label(screen, "A   J A S P E R   P R O D U C T I O N", (63, 73), (20, ICE))
    label(screen, "FORCE", (46, 108), (132, WHITE))
    label(screen, "FIELD", (46, 194), (132, ICE))
    for index, name in enumerate(CHOICES):
        active = index == int(not game.enhanced)
        rect = button(index)
        pg.draw.rect(screen, ICE if active else DARK, rect)
        color = DARK if active else WHITE
        label(screen, name, (80, rect.y + 14), (34, color))
        hint = "ENHANCED" if index == 0 else "ORIGINAL"
        label(screen, hint, (268, rect.y + 21), (18, color))
    label(
        screen,
        "ENTER   Briefing + loadout     /     ESC   Exit",
        (60, 517),
        (22, WHITE),
    )
    pg.display.flip()


def viewmodel(game: Game) -> None:
    player = game.player
    weapon = player.current_weapon
    state = player.weapon_state[weapon]
    reload_time = cfg.WEAPONS[weapon].get("reload_time", 60)
    dip = (
        140 * math.sin(math.pi * state["reload_timer"] / reload_time)
        if state["reloading"]
        else 0
    )
    kick = min(1.0, player.shoot_timer / cfg.WEAPONS[weapon]["cooldown"])
    x = WIDTH // 2 - max(-10, min(10, int(player.sway_amount * 150)))
    y = HEIGHT - 324 + int(dip + kick * 16 + math.sin(player.bob_phase) * 8)
    if weapon == "hive":
        from .hive import launcher

        game.screen.blit(launcher(), (x - 19, y - 24))
        return
    if weapon == "boozer":
        from .gas import companion

        game.screen.blit(companion(), (x - 117, y - 36))
        if game.combat_system.gas.flash > 15:
            pg.draw.line(game.screen, "#ffc27d", (402, HEIGHT), (506, HEIGHT - 235), 6)
            pg.draw.ellipse(game.screen, "#ffad35", (489, HEIGHT - 283, 32, 55))
            pg.draw.circle(game.screen, WHITE, (505, HEIGHT - 247), 10)
        return
    tools = ("slimer", "c4", "blower", "polesaw")
    if weapon in tools:
        game.screen.blit(model("implements", tools.index(weapon)), (x, y))
        return
    index = MODELS.get(weapon, 3)
    if player.shooting and kick > 0.65 and not game.paused:
        muzzle = (x + (194, 98, 96, 96)[index], y + 48)
        firelight.flash(
            game.screen, *muzzle, 21, firelight.PAINT.get(weapon, firelight.HOT)
        )
    game.screen.blit(firelight.equipment(weapon), (x, y))


def visor(game: Game) -> None:
    screen, player = game.screen, game.player
    enemies = len(game.entity_manager.get_active_enemies())
    objective = f"{enemies:02}   HOSTILES" if enemies else "ENTER PORTAL"
    pg.draw.rect(screen, DARK, (22, 22, 282, 42))
    label(screen, f"SECTOR   {game.level:02}", (36, 35), (22, ICE))
    label(screen, objective, (156, 35), (22, WHITE))
    pg.draw.rect(screen, DARK, (22, HEIGHT - 112, 256, 91))
    label(screen, f"+ {player.health:03}", (34, HEIGHT - 103), (42, WHITE))
    label(
        screen,
        f"{game.lives} LIVES    /    {game.kills} KILLS",
        (135, HEIGHT - 93),
        (19, AMBER),
    )
    bars = [
        (player.health / player.max_health, "#fc6346"),
        (player.shield_timer / cfg.SHIELD_MAX_DURATION, ICE),
        (player.stamina / player.max_stamina, AMBER),
    ]
    for i, (ratio, color) in enumerate(bars):
        rect = pg.Rect(36, HEIGHT - 66 + i * 12, 226, 7)
        pg.draw.rect(screen, "#23334a", rect)
        rect.width = int(226 * ratio)
        pg.draw.rect(screen, color, rect)
    if player.shield_active:
        pg.draw.rect(screen, ICE, (0, 0, WIDTH, HEIGHT), 6)
        label(screen, "FIELD ACTIVE", (WIDTH // 2 - 60, HEIGHT // 2 + 92), (24, ICE))
    weapon = player.current_weapon
    state = player.weapon_state[weapon]
    ammo = str(state["clip"]) if weapon != "plasma" else f'{state["heat"]:.0%} HEAT'
    if state["reloading"] or state["overheated"]:
        ammo = "RELOADING" if state["reloading"] else "COOLING"
    pg.draw.rect(screen, DARK, (WIDTH - 250, HEIGHT - 96, 228, 75))
    label(
        screen,
        cfg.WEAPONS[weapon]["name"].upper(),
        (WIDTH - 234, HEIGHT - 85),
        (23, ICE),
    )
    label(screen, ammo, (WIDTH - 234, HEIGHT - 63), (38, WHITE))
    for dx, dy in [(0, 1), (0, -1), (-1, 0), (1, 0)]:
        start = (WIDTH // 2 + dx * 6, HEIGHT // 2 + dy * 6)
        end = (WIDTH // 2 + dx * 16, HEIGHT // 2 + dy * 16)
        pg.draw.line(screen, DARK, start, end, 5)
        pg.draw.line(screen, WHITE, start, end, 2)
    pg.draw.circle(screen, ICE, (WIDTH // 2, HEIGHT // 2), 2)
    render_messages(game.ui_renderer, game)
    if game.paused:
        render_pause_overlay(game.ui_renderer, game)
