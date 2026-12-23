"""A skippable flight through the exit after the level timer has stopped."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from . import crew, rig, salvage
from .breach import SKY_BAND, environment
from .breach_ui import AMBER, ICE, WHITE
from .chart import ZONES
from .firelight import flare, glow
from .mission import center

if TYPE_CHECKING:
    from .game import Game


@lru_cache(maxsize=1)
def vista(level: int) -> pg.Surface:
    sky = environment(level)[0]
    plate = pg.transform.smoothscale(
        sky.subsurface(0, sky.get_height() - SKY_BAND, sky.get_width() // 4, SKY_BAND),
        (1280, 720),
    )
    plate.fill((88, 114, 146), special_flags=pg.BLEND_RGB_MULT)
    return plate


@lru_cache(maxsize=1)
def flash() -> pg.Surface:
    layer = pg.Surface((1280, 720))
    layer.fill((98, 196, 242))
    light = glow((255, 217, 175), 320)
    layer.blit(
        light,
        light.get_rect(center=layer.get_rect().center),
        special_flags=pg.BLEND_RGB_ADD,
    )
    return layer


def draw(game: Game) -> bool:
    if game.exit_started is None:
        return False
    t = (
        0.0
        if game.exit_started < 0
        else (pg.time.get_ticks() - game.exit_started) / 1800
    )
    if t >= 1:
        game.exit_started = None
        return False
    screen = game.screen
    origin = pg.Vector2(screen.get_rect().center)
    screen.blit(vista(game.level), (0, 0))
    rush = max(0.0, (t - 0.46) / 0.54) ** 2
    size = round(430 + 130 * t + 700 * rush)
    ring = pg.transform.smoothscale(salvage.part(0), (size, size))
    screen.blit(ring, ring.get_rect(center=origin))
    core = salvage.vortex()
    spin = pg.transform.rotate(core, t * 210)
    inner = round(size * 0.62)
    disc = spin.subsurface(core.get_rect(center=spin.get_rect().center))
    swirl = pg.transform.smoothscale(disc, (inner, inner))
    screen.blit(swirl, swirl.get_rect(center=origin))
    for i in range(116):
        z = (i * 0.618 + t * 0.6 + rush) % 1
        direction = pg.Vector2(1, 0).rotate(i * 137.5 + t * 36)
        tip = origin + direction * (55 + 740 * z**3)
        if screen.get_rect().collidepoint(tip):
            pg.draw.aaline(
                screen,
                ICE if i % 4 else AMBER,
                tip,
                tip - direction * z**2 * (32 + 190 * rush),
            )
            if i % 5 == 0:
                flare(screen, round(tip.x), round(tip.y), 2, salvage.CYAN)
    if t < 0.66:
        flight = (t / 0.66) ** 1.6
        step = 6 if t > 0.32 else crew.stride(game.hero, t * 11)[0]
        height = round(rig.HEIGHTS[game.hero] * (1 - flight))
        actor = crew.sprite(game.hero, step, max(1, height))
        feet = origin + pg.Vector2(-235, 355) * (1 - flight)
        feet.y -= 112 * math.sin(math.pi * flight)
        screen.blit(actor, actor.get_rect(midbottom=feet))
    pulse = math.exp(-(((t - 0.68) / 0.1) ** 2))
    if pulse > 0.01:
        layer = flash()
        layer.set_alpha(round(172 * pulse))
        screen.blit(layer, (0, 0))
    for y in (0, 656):
        pg.draw.rect(screen, "#040d19", (0, y, 1280, 64))
    zone = ZONES[(game.level - 1) % len(ZONES)].upper()
    center(
        screen,
        f"SECTOR  {game.level:02}     /     {zone}     /     CLEAR",
        32,
        (30, ICE),
    )
    center(screen, "SPACE   /   A      Skip", 687, (22, WHITE))
    pg.draw.rect(screen, ICE, (0, 654, round(1280 * t), 2))
    pg.display.flip()
    if game.exit_started < 0:
        game.exit_started = pg.time.get_ticks()
    return True
