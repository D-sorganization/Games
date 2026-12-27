"""Mission briefing and weapon inspection."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame as pg

from . import breach_ui, camera, crew
from . import constants as cfg
from . import outfitter as ui
from .chart import ZONES
from .design import (
    AMBER,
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
from .game_session import kit
from .input_manager import TOOL_KEYS

if TYPE_CHECKING:
    from .game import Game

PREVIEW = pg.Rect(975, 25, 289, 478)
OPTIONS = pg.Rect(16, 25, 370, 478)
PACK = pg.Rect(392, 25, 577, 478)
DEPLOY = pg.Rect(390, 600, 500, 70)


def _settings(game: Game, mouse: tuple[int, int]) -> None:
    screen = game.screen
    glass(screen, OPTIONS)
    zone = ZONES[(game.selected_start_level - 1) % len(ZONES)]
    text(
        screen,
        f"{game.edition.title}    /    SECTOR {game.selected_start_level:02}",
        38,
        49,
        15,
        ICE,
        bold=True,
    )
    text(screen, "Mission briefing", 36, 84, 36, MILK, bold=True)
    for i, (title, value) in enumerate(
        (
            ("Arena size", game.selected_map_size),
            ("Difficulty", game.selected_difficulty),
            (zone, game.selected_start_level),
            ("Lives", game.selected_lives),
            ("Aim assist", "ON" if game.aim_assist else "OFF"),
        )
    ):
        box = ui.setting(i) if i < 4 else ui.ASSIST
        active = game.arsenal_index is None and i == game.setup_row
        pg.draw.rect(screen, "#184958" if active else "#102538", box, border_radius=4)
        if box.collidepoint(mouse):
            pg.draw.rect(screen, ICE, box, 1, 4)
        text(screen, title, box.x + 14, box.centery, 18, MILK)
        if i == 4:
            text(screen, "A / LS", box.x + 113, box.centery, 14, FAINT, bold=True)
        text(screen, "<", box.x + 193, box.centery, 22, SKY)
        text(
            screen,
            str(value),
            box.x + 254,
            box.centery,
            19,
            ICE,
            bold=True,
            align="center",
            width=86,
        )
        text(screen, ">", box.x + 304, box.centery, 22, SKY)
    if game.squad_mode:
        pg.draw.rect(screen, "#163347", ui.COMMAND, border_radius=4)
        text(screen, "O / RS    Orders", 52, 392, 16, SKY)
        text(screen, game.orders, 347, 392, 16, ICE, align="right", bold=True)
    else:
        text(screen, "Clear the maze. Hunt the guardian.", 40, 391, 16, FAINT)
    keycap(screen, "L", 38, 424, 25, AMBER)
    text(
        screen, "Load sector   " + game.checkpoint_status, 75, 423, 16, AMBER, width=282
    )
    camera.button(game, camera.SETUP_VIEW)


def _arsenal(game: Game, mouse: tuple[int, int]) -> str:
    screen = game.screen
    glass(screen, PACK, AMBER)
    bag = kit(game)
    text(
        screen,
        f"{len(bag):02} / {len(cfg.WEAPONS)}   PACKED",
        409,
        49,
        15,
        AMBER,
        bold=True,
    )
    text(screen, "Loadout", 407, 83, 36, bold=True)
    box = ui.PRESET
    pg.draw.rect(screen, "#16374a", box, border_radius=4)
    if box.collidepoint(mouse):
        pg.draw.rect(screen, ICE, box, 1, 4)
    keycap(screen, "P", box.x + 10, box.centery)
    text(
        screen,
        ui.PRESETS[game.preset].upper(),
        box.centerx + 9,
        box.centery,
        17,
        ICE,
        bold=True,
        align="center",
    )
    text(screen, ">", box.right - 20, box.centery, 21, SKY)
    selected = game.arsenal_index
    for i, (name, data) in enumerate(cfg.WEAPONS.items()):
        box = ui.slot(i)
        hover = box.collidepoint(mouse)
        if hover and game.arsenal_index is None:
            selected = i
        packed = name in bag
        color = ICE if packed else "#c2d1db"
        pg.draw.rect(screen, "#13404c" if packed else "#102236", box, border_radius=3)
        if packed:
            pg.draw.rect(screen, ICE, (box.x + 1, box.y + 5, 3, box.h - 10))
        if i == selected or hover:
            pg.draw.rect(screen, AMBER if i == selected else SKY, box, 2, 3)
        text(screen, data["name"], box.x + 10, box.centery, 16, color, width=125)
        key = (
            game.input_manager.get_key_name(name) if name in TOOL_KEYS else data["key"]
        )
        text(
            screen,
            key,
            box.right - 9,
            box.centery,
            16,
            color,
            bold=True,
            align="right",
            width=30,
        )
    keycap(screen, "TAB", 410, 472, 44, AMBER)
    text(screen, "Switch panel", 464, 472, 16, FAINT)
    keycap(screen, "SPACE", 610, 472, 63, AMBER)
    text(screen, "Pack or remove", 684, 472, 16, FAINT)
    return list(cfg.WEAPONS)[selected] if selected is not None else bag[0]


def _inspect(game: Game, key: str) -> None:
    from .armory import receiver

    screen = game.screen
    data = cfg.WEAPONS[key]
    glass(screen, PREVIEW, SKY)
    x, y = PREVIEW.centerx, 189
    ink = ICE if key in kit(game) else FAINT
    text(screen, "WEAPON INSPECTION", x - 125, 49, 15, SKY, bold=True)
    text(screen, data["name"], x - 126, 83, 32, MILK, bold=True, width=255)
    for radius in (51, 72):
        pg.draw.circle(screen, TRACK, (x, y), radius, 1)
    for a in range(0, 360, 15):
        dx, dy = math.cos(math.radians(a)), math.sin(math.radians(a))
        pg.draw.line(
            screen, "#496478", (x + 72 * dx, y + 72 * dy), (x + 76 * dx, y + 76 * dy)
        )
    stock = receiver(key, 244)
    screen.blit(
        stock,
        stock.get_rect(
            center=(x, y + round(3 * math.sin(pg.time.get_ticks() * 0.003)))
        ),
    )
    packed = kit(game)
    if key == packed[0]:
        mode = "STARTING WEAPON"
    else:
        mode = "PACKED" if key in packed else "AVAILABLE"
    text(screen, mode, x, 284, 16, ink, bold=True, align="center")
    for i, (name, value, limit) in enumerate(
        (
            ("Damage", data["damage"], 120),
            ("Range", data["range"], 30),
            ("Magazine", data.get("clip_size", 0), 50),
        )
    ):
        row = 316 + i * 26
        text(screen, name, x - 124, row, 16, FAINT)
        heat = key == "plasma" and i == 2
        if not heat:
            strip(screen, pg.Rect(x - 45, row - 3, 110, 6), value / limit, SKY, 10)
        text(
            screen,
            "HEAT" if heat else str(value),
            x + 118,
            row,
            17,
            MILK,
            bold=True,
            align="right",
            width=49,
        )
    pg.draw.line(screen, TRACK, (x - 124, 391), (x + 124, 391))
    hint = ui.DETAILS[key].replace("Right-click", "Alt")
    first, _, second = hint.partition(". ")
    text(screen, first + ". " if second else first, x - 123, 414, 16, MILK, width=248)
    text(
        screen, second or "Alt fires a field pulse.", x - 123, 440, 16, AMBER, width=248
    )
    text(screen, "Pistol always included", x - 123, 478, 15, FAINT)


def draw(game: Game) -> None:
    """Fit every active selection and the preview on one 1280 by 720 frame."""
    from .wizard import SETUP

    screen = game.screen
    breach_ui.backdrop(screen)
    mouse = pg.mouse.get_pos()
    _settings(game, mouse)
    key = _arsenal(game, mouse)
    _inspect(game, key)
    crew.roster(game)
    for box, title, hint in (
        (SETUP, "Controls", "F2 / Back     Configure"),
        (
            ui.MODE,
            "Squad   /   10" if game.squad_mode else "Solo   /   1",
            "S / LB     Switch mode",
        ),
    ):
        glass(screen, box, AMBER if box.collidepoint(mouse) else ICE)
        text(screen, title, box.x + 18, box.centery, 23, MILK, bold=True)
        text(screen, hint, box.right - 18, box.centery, 16, SKY, align="right")
    pg.draw.polygon(screen, MILK if DEPLOY.collidepoint(mouse) else ICE, shape(DEPLOY))
    text(
        screen,
        "ENTER     /     DEPLOY",
        DEPLOY.centerx,
        DEPLOY.centery,
        28,
        INK,
        bold=True,
        align="center",
    )
    if game.squad_mode:
        text(
            screen,
            "F1–F10    Take point      F11    Quality",
            1252,
            691,
            15,
            ICE,
            align="right",
        )
    pg.display.flip()
