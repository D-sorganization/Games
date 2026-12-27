"""Live mission readouts. All resources come from the firing and movement state."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, NamedTuple

import pygame as pg

from . import constants as cfg
from . import crew
from .chart import ZONES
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
    strip,
    text,
)

if TYPE_CHECKING:
    from .game import Game
    from .player import Player

RUNNER = pg.Rect(20, 583, 299, 117)
WEAPON = pg.Rect(986, 579, 274, 121)
RIFT = pg.Rect(20, 533, 299, 44)
MISSION = pg.Rect(20, 19, 316, 58)


class Magazine(NamedTuple):
    """Display strings and normalized fill for a clip, heat sink or reload."""

    value: str
    mode: str
    ratio: float
    capacity: str


def magazine(player: Player) -> Magazine:
    """Translate live weapon state without changing its clocks."""
    key = player.current_weapon
    spec = cfg.WEAPONS[key]
    state = player.weapon_state[key]
    if key == "plasma":
        heat = min(1.0, max(0.0, state["heat"] / spec.get("max_heat", 1.0)))
        return Magazine(
            f"{heat:.0%}", "COOLING" if state["overheated"] else "HEAT", heat, ""
        )
    capacity = spec["clip_size"]
    if state["reloading"]:
        ticks = state["reload_timer"]
        progress = 1 - min(1.0, max(0.0, ticks / spec.get("reload_time", 60)))
        return Magazine(
            f"{math.ceil(max(0, ticks) / 6) / 10:.1f}s", "RELOADING", progress, ""
        )
    return Magazine(str(state["clip"]), "MAG", state["clip"] / capacity, str(capacity))


def _mission(game: Game) -> None:
    screen = game.screen
    count = len(game.entity_manager.get_active_enemies())
    color = CORAL if count else ICE
    glass(screen, MISSION, SKY)
    text(screen, f"{game.level:02}", 37, 47, 37, ICE, bold=True, width=45)
    pg.draw.line(screen, "#385669", (91, 31), (91, 64))
    text(screen, "SECTOR", 104, 34, 13, FAINT, bold=True)
    text(
        screen,
        ZONES[(game.level - 1) % len(ZONES)].upper(),
        104,
        55,
        21,
        MILK,
        bold=True,
        width=109,
    )
    pg.draw.circle(screen, color, (229, 47), 4)
    if count:
        label = "HOSTILE" if count == 1 else "HOSTILES"
        text(screen, f"{count:02} {label}", 242, 47, 16, MILK, bold=True, width=82)
    else:
        text(screen, "FIND PORTAL", 242, 47, 16, color, bold=True, width=82)


def _runner(game: Game) -> None:
    p, screen = game.player, game.screen
    glass(screen, RUNNER, CORAL if p.health < 30 else ICE)
    x, y = RUNNER.topleft
    if game.hero in crew.NAMES:
        portrait = crew.sprite(game.hero, 0, 61)
        screen.blit(portrait, portrait.get_rect(center=(x + 46, y + 45)))
    text(
        screen,
        game.hero.upper(),
        x + 45,
        y + 91,
        17,
        MILK,
        align="center",
        width=72,
        bold=True,
    )
    text(screen, f"{game.lives} LIVES", x + 90, y + 17, 15, MILK, bold=True, width=80)
    text(
        screen,
        f"{game.kills:02} KILLS",
        x + 280,
        y + 17,
        15,
        AMBER,
        bold=True,
        align="right",
        width=98,
    )
    for i, (name, value, maximum, ink) in enumerate(
        (
            ("HP", p.health, p.max_health, CORAL),
            ("FIELD", p.shield_timer, cfg.SHIELD_MAX_DURATION, ICE),
            ("RUN", p.stamina, p.max_stamina, AMBER),
        )
    ):
        row = y + 41 + 24 * i
        ratio = max(0.0, min(1.0, value / maximum))
        text(screen, name, x + 90, row, 14, ink, bold=True)
        strip(screen, pg.Rect(x + 133, row - 4, 111, 8), ratio, ink, 6)
        number = round(value if i == 0 else ratio * 100)
        text(
            screen,
            str(number),
            x + 282,
            row,
            17,
            MILK,
            align="right",
            bold=True,
            width=34,
        )


def _actions(game: Game) -> None:
    p, screen, s = game.player, game.screen, game.sector
    remaining = s.cooldown
    active = bool(s.anchor)
    ready = active or not remaining
    color = AMBER if active else ICE if ready else FAINT
    glass(screen, RIFT, color)
    x, y = RIFT.left + 13, RIFT.centery
    keycap(screen, game.input_manager.get_key_name("warp"), x, y, 33, color)
    label = "RETURN" if active else "RIFT"
    text(screen, label, x + 41, y, 16, color, bold=True)
    if remaining:
        ticks = s.return_ticks if active else remaining
        text(
            screen,
            f"{math.ceil(ticks / 6) / 10:.1f}s",
            x + 135,
            y,
            16,
            MILK,
            align="right",
        )
    if active:
        from .sector import RETURN_WINDOW

        strip(
            screen,
            pg.Rect(x + 40, y + 13, 96, 3),
            s.return_ticks / RETURN_WINDOW,
            color,
        )
    pg.draw.line(screen, TRACK, (x + 148, y - 11), (x + 148, y + 11))
    ready = p.stamina >= cfg.DASH_STAMINA_COST and not p.dash_cooldown
    keycap(
        screen,
        game.input_manager.get_key_name("dash"),
        x + 163,
        y,
        33,
        ICE if ready else FAINT,
    )
    text(screen, "DASH", x + 204, y, 16, ICE if ready else FAINT, bold=True)
    strip(
        screen,
        pg.Rect(x + 250, y - 7, 17, 14),
        1 - p.dash_cooldown / cfg.DASH_COOLDOWN,
        ICE if ready else FAINT,
        3,
    )


def _weapon(game: Game) -> None:
    p, screen = game.player, game.screen
    spec = cfg.WEAPONS[p.current_weapon]
    status = magazine(p)
    color = AMBER if status.mode in ("COOLING", "RELOADING") else ICE
    if (
        status.mode == "MAG"
        and status.ratio <= 0.2
        or status.mode == "HEAT"
        and status.ratio >= 0.8
    ):
        color = CORAL
    glass(screen, WEAPON, color)
    x, y = WEAPON.topleft
    text(screen, spec["name"].upper(), x + 16, y + 20, 22, MILK, bold=True, width=192)
    from .input_manager import TOOL_KEYS

    key = (
        game.input_manager.get_key_name(p.current_weapon)
        if p.current_weapon in TOOL_KEYS
        else spec["key"]
    )
    keycap(screen, key, x + 219, y + 20, 40, SKY)
    text(screen, status.value, x + 16, y + 55, 37, color, bold=True, width=83)
    if status.capacity:
        text(
            screen,
            "/ " + status.capacity,
            x + 75,
            y + 58,
            17,
            FAINT,
            bold=True,
            width=39,
        )
    text(screen, status.mode, x + 252, y + 46, 14, color, bold=True, align="right")
    cuts = min(16, int(status.capacity)) if status.capacity else 1
    strip(screen, pg.Rect(x + 125, y + 58, 128, 8), status.ratio, color, cuts)
    pg.draw.line(screen, TRACK, (x + 16, y + 77), (x + 253, y + 77))
    delay = p.secondary_cooldown
    reason = game.combat_system.secondary_blocker()
    alt = f"{math.ceil(delay / 6) / 10:.1f}s" if delay else reason or "READY"
    accent = AMBER if delay or reason else ICE
    text(screen, "ALT", x + 16, y + 96, 16, FAINT, bold=True)
    text(screen, alt.upper(), x + 52, y + 96, 16, accent, bold=True, width=142)
    fill = 1 - delay / cfg.SECONDARY_COOLDOWN if not reason or delay else 0.0
    strip(screen, pg.Rect(x + 205, y + 92, 48, 8), fill, accent, 4)


def _reticle(game: Game) -> None:
    screen, p = game.screen, game.player
    x, y = screen.get_rect().center
    bloom = round(7 * min(1, p.shoot_timer / cfg.WEAPONS[p.current_weapon]["cooldown"]))
    gap = (4 if p.zoomed else 7) + bloom
    color = ICE if p.shield_active else MILK
    for u, v in ((-1, 0), (1, 0), (0, 1), (0, -1)):
        start = x + u * gap, y + v * gap
        end = x + u * (gap + 9), y + v * (gap + 9)
        pg.draw.line(screen, INK, start, end, 4)
        pg.draw.line(screen, color, start, end, 2)
    pg.draw.circle(screen, INK, (x, y), 3)
    pg.draw.circle(screen, ICE, (x, y), 2)
    m = magazine(p)
    if m.mode in ("COOLING", "RELOADING"):
        circle = pg.Rect(x - 25, y - 25, 50, 50)
        pg.draw.circle(screen, INK, (x, y), 25, 3)
        pg.draw.arc(
            screen, AMBER, circle, math.pi / 2, math.pi / 2 + math.tau * m.ratio, 3
        )
    if p.shield_active or p.absorb_ticks or p.damage_flash_timer:
        hit = p.damage_flash_timer > 0
        tag = "DAMAGE" if hit else "ABSORBED" if p.absorb_ticks else "FIELD ACTIVE"
        accent = CORAL if hit else ICE
        glass(screen, pg.Rect(x - 74, 95, 148, 30), accent)
        text(screen, tag, x, 110, 18, accent, align="center", bold=True)


def draw(game: Game) -> None:
    """Compose the live frame before pause and squad overlays."""
    from . import impacts
    from .motion import reduced

    impacts.draw(game.screen, game.player, steady=reduced(game))
    _mission(game)
    _runner(game)
    _actions(game)
    _weapon(game)
    _reticle(game)
