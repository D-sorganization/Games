"""Breach front end and visor instruments."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from . import constants as cfg
from . import firelight
from .breach import HEIGHT, WIDTH, art
from .edition import Edition
from .ui_hud_views import render_messages, render_pause_overlay

if TYPE_CHECKING:
    from .game import Game

ICE = "#68f8ff"
WHITE = "#e6f6ff"
AMBER = "#ffae58"
DARK = "#061120"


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
    return pg.Rect(60, 345 + index * 64, 402, 54)


def scenery_button() -> pg.Rect:
    return pg.Rect(60, 539, 402, 42)


def title(game: Game) -> None:
    screen = game.screen
    backdrop(screen)
    label(screen, "A   J A S P E R   P R O D U C T I O N", (63, 73), (20, ICE))
    label(screen, "FORCE", (46, 108), (132, WHITE))
    label(screen, "FIELD", (46, 194), (132, ICE))
    label(screen, "CHOOSE EDITION", (62, 310), (21, AMBER))
    for index, edition in enumerate(Edition):
        active = edition is game.edition
        rect = button(index)
        pg.draw.rect(screen, ICE if active else DARK, rect, border_radius=8)
        if rect.collidepoint(pg.mouse.get_pos()):
            pg.draw.rect(screen, AMBER, rect, 2, border_radius=8)
        color = DARK if active else WHITE
        label(screen, edition.title, (80, rect.y + 14), (34, color))
        badge = font(18).render(edition.badge, True, DARK if active else ICE)
        screen.blit(badge, badge.get_rect(midright=(rect.right - 20, rect.centery)))
    if game.edition is Edition.TERRAIN:
        rect = scenery_button()
        pg.draw.rect(screen, DARK, rect, border_radius=7)
        edge = AMBER if rect.collidepoint(pg.mouse.get_pos()) else ICE
        pg.draw.rect(screen, edge, rect, 1, border_radius=7)
        label(screen, "SCENERY", (80, rect.y + 14), (20, WHITE))
        style = "3D  /  GPU" if game.rich_terrain else "STEPPED  /  CPU"
        option = font(21).render(f"<    {style}    >", True, edge)
        screen.blit(option, option.get_rect(midright=(rect.right - 20, rect.centery)))
    label(
        screen,
        "ENTER    Mission briefing                 ESC    Exit",
        (60, 607),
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

    x = WIDTH // 2 - max(-10, min(10, int(player.sway_amount * 150)))
    y = HEIGHT - 324 + int(dip + math.sin(player.bob_phase) * 8)
    from .armory import carry

    carry(game, x, y)
    if weapon == "boozer" and game.combat_system.gas.flash > 15:
        pg.draw.line(game.screen, "#ffc27d", (402, HEIGHT), (506, HEIGHT - 235), 6)
        firelight.flare(game.screen, 506, HEIGHT - 235, 16, firelight.HOT)


def panel(screen: pg.Surface, box: pg.Rect, accent: str) -> None:
    x, y, w, h = box.x, box.y, box.width, box.height
    shape = [
        (x, y + 9),
        (x + 9, y),
        (x + w, y),
        (x + w, y + h - 9),
        (x + w - 9, y + h),
        (x, y + h),
    ]
    pg.draw.polygon(screen, DARK, shape)
    pg.draw.lines(screen, "#34506a", True, shape, 2)
    pg.draw.lines(
        screen, accent, False, [(x, y + 19), shape[0], shape[1], (x + 42, y)], 3
    )


def visor(game: Game) -> None:
    from .crew import NAMES, sprite

    screen, player = game.screen, game.player
    enemies = len(game.entity_manager.get_active_enemies())
    objective = f"{enemies:02} HOSTILES" if enemies else "ENTER PORTAL"
    panel(screen, pg.Rect(22, 22, 293, 45), ICE)
    label(screen, f"SECTOR  {game.level:02}", (38, 37), (23, ICE))
    label(screen, objective, (160, 37), (23, WHITE))
    y = HEIGHT - 118
    panel(screen, pg.Rect(22, y, 239, 98), ICE)
    if game.hero in NAMES:
        screen.blit(sprite(game.hero, 0, 51), (31, y + 15))
    label(screen, game.hero.upper(), (38, y + 70), (17, WHITE))
    label(
        screen, f"{game.lives} LIVES     {game.kills} KILLS", (101, y + 9), (18, WHITE)
    )
    for i, (name, value, limit, color) in enumerate(
        (
            ("HP", player.health, player.max_health, "#ff7762"),
            ("FIELD", player.shield_timer, cfg.SHIELD_MAX_DURATION, ICE),
            ("RUN", player.stamina, player.max_stamina, AMBER),
        )
    ):
        top = y + 31 + i * 21
        label(screen, name, (95, top), (17, color))
        n = round(80 * max(0, min(1, value / limit)))
        pg.draw.rect(screen, "#243950", (132, top + 2, 80, 7))
        pg.draw.rect(screen, color, (132, top + 2, n, 7))
        for tick in range(1, 5):
            pg.draw.rect(screen, DARK, (132 + 16 * tick, top + 2, 2, 7))
        label(screen, str(round(value * 100 / limit)), (220, top), (18, WHITE))
    if player.shield_active or player.absorb_ticks or player.damage_flash_timer:
        hit = player.damage_flash_timer > 0
        color = "#ff7762" if hit else ICE
        status = (
            "DAMAGE" if hit else "ABSORBED" if player.absorb_ticks else "FIELD ACTIVE"
        )
        glyph = font(24).render(status, True, color, DARK)
        screen.blit(glyph, glyph.get_rect(center=(WIDTH // 2, 110)))
    weapon = player.current_weapon
    state = player.weapon_state[weapon]
    ammo = str(state["clip"]) if weapon != "plasma" else f'{state["heat"]:.0%} HEAT'
    if state["reloading"] or state["overheated"]:
        ammo = "RELOADING" if state["reloading"] else "COOLING"
    panel(screen, pg.Rect(WIDTH - 242, HEIGHT - 114, 220, 94), AMBER)
    remaining = player.secondary_cooldown
    blocked = game.combat_system.secondary_blocker()
    if blocked and not remaining:
        remaining = cfg.SECONDARY_COOLDOWN
        text = blocked
    else:
        text = f"ALT   {math.ceil(remaining/6)/10:.1f}s" if remaining else "ALT   READY"
    label(screen, text, (WIDTH - 225, HEIGHT - 48), (19, AMBER if remaining else ICE))
    for i in range(4):
        x = WIDTH - 77 + i * 10
        pg.draw.line(
            screen,
            AMBER if remaining * 4 <= (3 - i) * cfg.SECONDARY_COOLDOWN else "#274256",
            (x, HEIGHT - 36),
            (x + 4, HEIGHT - 47),
            5,
        )
    label(
        screen,
        cfg.WEAPONS[weapon]["name"].upper(),
        (WIDTH - 225, HEIGHT - 102),
        (23, ICE),
    )
    label(screen, ammo, (WIDTH - 225, HEIGHT - 80), (38, WHITE))
    for dx, dy in [(0, 1), (0, -1), (-1, 0), (1, 0)]:
        start = (WIDTH // 2 + dx * 6, HEIGHT // 2 + dy * 6)
        end = (WIDTH // 2 + dx * 16, HEIGHT // 2 + dy * 16)
        pg.draw.line(screen, DARK, start, end, 5)
        pg.draw.line(screen, WHITE, start, end, 2)
    pg.draw.circle(screen, ICE, (WIDTH // 2, HEIGHT // 2), 2)
    render_messages(game.ui_renderer, game)
    if game.paused:
        render_pause_overlay(game.ui_renderer, game)
