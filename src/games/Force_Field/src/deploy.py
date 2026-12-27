"""Load a sector at the briefing boundary while the simulation is still stopped."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame as pg

from . import armory, breach_ui, rig, turntable
from .chart import ZONES
from .crew import NAMES
from .design import AMBER, FAINT, ICE, MILK, SKY, glass, keycap, strip, text
from .edition import Edition, uses_models
from .sector import GUARDS

if TYPE_CHECKING:
    from .game import Game

TIPS = (
    ("next_weapon", "Hold to open the weapon wheel. Release to equip."),
    ("dash", "Dash through a crowd to get clear of an attack."),
    ("reload", "Stand near a fallen runner and reload to revive them."),
    ("camera", "Change your view at any time, even during a jump."),
)


def card(game: Game, step: int, total: int, message: str) -> None:
    """Show actual loading steps and a control from the current key layout."""
    screen = game.screen
    breach_ui.backdrop(screen)
    glass(screen, pg.Rect(58, 378, 580, 279))
    level = game.level
    text(
        screen,
        f"{game.edition.title}    /    SECTOR {level:02}",
        88,
        415,
        18,
        ICE,
        bold=True,
    )
    text(screen, ZONES[(level - 1) % len(ZONES)], 86, 467, 72, MILK, bold=True)
    text(screen, message, 88, 526, 19, FAINT)
    text(screen, f"{step / total:.0%}", 606, 526, 20, SKY, align="right", bold=True)
    strip(screen, pg.Rect(88, 551, 518, 7), step / total, ICE, total)
    action, hint = TIPS[(level - 1) % len(TIPS)]
    if action == "reload" and not game.squad_mode:
        action, hint = TIPS[0]
    keycap(screen, game.input_manager.get_key_name(action), 88, 605, 70, AMBER)
    text(screen, hint, 174, 605, 18, MILK, width=426)
    pg.display.flip()
    pg.event.pump()


def prepare(game: Game) -> None:
    """Warm current enemies and guardian only, using the actual renderer selected."""
    roster = sorted({b.enemy_type for b in game.entity_manager.get_active_enemies()})
    roster.append(GUARDS[(game.level - 1) % len(GUARDS)])
    crew = NAMES if game.squad_mode else (game.hero,)
    total = 3 + len(roster) + len(crew)
    card(game, 0, total, "Mapping terrain")
    # The GL backend can fall back during shader compilation. Observe the
    # successful pass before deciding which material library to open.
    game.raycaster.draw(game, 0)
    if not uses_models(game.raycaster):
        if game.animated_sprites or game.edition is Edition.BREACH:
            for i, key in enumerate(roster, 1):
                card(game, i, total, "Identifying hostiles")
                turntable.frames(key)
        for i, name in enumerate(crew, len(roster) + 1):
            card(game, i, total, "Assembling crew")
            rig.frame(name, 0)
        card(game, total - 2, total, "Equipping " + game.hero)
        armory.sleeve(game.hero)
        armory.receiver(
            game.player.current_weapon, armory.width_for(game.player.current_weapon)
        )
    card(game, total - 1, total, "Checking visor")
    from .instruments import draw

    draw(game)
    card(game, total, total, "Ready")
    game.level_start_time = pg.time.get_ticks()
