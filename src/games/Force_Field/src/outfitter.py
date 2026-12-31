"""Mission setup and weapon selection. Input shares the drawn hit boxes."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame as pg

from . import camera, crew, squad
from . import constants as cfg
from .game_session import SIGNATURE
from .midway import MIDWAY

if TYPE_CHECKING:
    from .game import Game

COMMAND = pg.Rect(38, 376, 328, 32)
ASSIST = pg.Rect(38, 329, 328, 43)
MODE = pg.Rect(900, 600, 360, 70)
PRESET = pg.Rect(753, 47, 192, 40)
PRESETS = ("Custom", "Midway", "Assault", "All weapons")


def cycle_kit(game: Game) -> None:
    """Cycle through quick packs, then restore the player's custom selection."""
    previous = getattr(game, "preset", 0)
    if previous == 0:
        game.custom_kit = game.loadout.copy()
    game.preset = (previous + 1) % len(PRESETS)
    packs = (
        game.custom_kit,
        MIDWAY,
        (
            "rifle",
            "shotgun",
            "minigun",
            "rocket",
            "plasma",
            "laser",
            "pulse",
            "freezer",
        ),
        tuple(cfg.WEAPONS),
    )
    game.loadout = [key for key in packs[game.preset] if key != "pistol"]
    if game.arsenal_index is not None and game.loadout:
        game.arsenal_index = list(cfg.WEAPONS).index(game.loadout[0])


DETAILS = {
    "duck": "Bank for bonus damage. Alt sends five ducks.",
    "pizza": "Cuts both ways. Alt sends three discs.",
    "popcorn": "Splits into eight kernels. Alt bursts early.",
    "bubble": "Trap a crowd. Alt pops all trapped targets.",
    "disco": "Plant a pulsing mirror ball. Alt drops one here.",
    "plunger": "Reel enemies in. Alt pulls you to a wall.",
    "lightning": "Fire a bolt. Alt calls a local storm.",
    "prism": "Freeze one. Alt shatters frozen packs.",
    "magnet": "Punch back. Alt draws a pack inward.",
    "bands": "Hold for rapid fire. Alt fans nine bands.",
    "snot": "Pin a group. Alt fires a three-way spray.",
    "diaper": "Lob toxic diapers. Alt ignites their clouds.",
    "hive": "Fire a seeking bee. Right-click to lob a swarm.",
    "boozer": "Left releases gas. Right strikes a match inside the field.",
    "slimer": "Aim up to lob gel. Alt ignites it.",
    "c4": "Stick a charge. Right-click to detonate all.",
    "blower": "Scatter a pack. Right-click to kick back.",
    "polesaw": "Cut at reach. Right-click for a wide sweep.",
    "pulse": "Lob a pulse into a tight cluster.",
    "rocket": "Splash damage at range.",
    "freezer": "Stop a pack in its tracks.",
    "flamethrower": "Spray burning fuel at close range.",
    "plasma": "Watch the heat gauge between volleys.",
    "minigun": "Hold fire to spin up the barrel.",
    "shotgun": "Close-range spread. Two shots per reload.",
    "laser": "Punch a beam down a long corridor.",
    "pistol": "Always packed as your backup.",
    "rifle": "Steady automatic fire at medium range.",
    "bfg": "High damage for heavy targets.",
}


def left() -> int:
    return 16


def slot(index: int) -> pg.Rect:
    if not 0 <= index < len(cfg.WEAPONS):
        raise ValueError("Invalid weapon slot")
    return pg.Rect(402 + index % 3 * 183, 125 + index // 3 * 32, 178, 29)


def setting(row: int) -> pg.Rect:
    return pg.Rect(left() + 22, 125 + row * 50, 328, 44)


def toggle(game: Game, index: int) -> None:
    name = list(cfg.WEAPONS)[index]
    if name == "pistol":
        return
    bag = (
        game.william_kit
        if name in SIGNATURE and game.hero == "William"
        else game.loadout
    )
    if bag is game.loadout:
        game.preset = 0
    if name in bag:
        bag.remove(name)
    else:
        bag.append(name)


def keyboard(game: Game, key: int) -> bool:
    if key == ord("p"):
        cycle_kit(game)
        return True
    if key == pg.K_o and game.squad_mode:
        squad.cycle(game)
        return True
    if key == ord("a"):
        game.aim_assist = not game.aim_assist
        return True
    if key == pg.K_s:
        game.squad_mode = not game.squad_mode
        return True
    if key == pg.K_c:
        game.hero = crew.NAMES[(crew.NAMES.index(game.hero) + 1) % len(crew.NAMES)]
        return True
    if hasattr(game, "input_manager") and key == game.input_manager.bindings.get(
        "camera"
    ):
        game.third_person = not game.third_person
        return True
    index = getattr(game, "arsenal_index", None)
    if key == pg.K_TAB:
        game.arsenal_index = 0 if index is None else None
        return True
    if not isinstance(index, int):
        return False
    moves = {pg.K_LEFT: -1, pg.K_RIGHT: 1, pg.K_UP: -3, pg.K_DOWN: 3}
    if key in (pg.K_UP, pg.K_DOWN):
        column = list(range(index % 3, len(cfg.WEAPONS), 3))
        step = 1 if key == pg.K_DOWN else -1
        game.arsenal_index = column[(column.index(index) + step) % len(column)]
    elif key in moves:
        game.arsenal_index = (index + moves[key]) % len(cfg.WEAPONS)
    elif key == pg.K_SPACE:
        toggle(game, index)
    elif key == pg.K_ESCAPE:
        game.arsenal_index = None
    else:
        return False
    return True


def pointer(game: Game, pos: tuple[int, int]) -> bool:
    if PRESET.collidepoint(pos):
        cycle_kit(game)
        return True
    if COMMAND.collidepoint(pos) and game.squad_mode:
        return keyboard(game, pg.K_o)
    if ASSIST.collidepoint(pos):
        return keyboard(game, ord("a"))
    if MODE.collidepoint(pos):
        return keyboard(game, pg.K_s)
    from . import wizard

    if wizard.SETUP.collidepoint(pos):
        wizard.launch(game)
        return True
    if crew.choose(game, pos):
        return True
    if camera.SETUP_VIEW.collidepoint(pos):
        game.third_person = not game.third_person
        return True
    for index in range(len(cfg.WEAPONS)):
        if slot(index).collidepoint(pos):
            game.arsenal_index = index
            toggle(game, index)
            return True
    return False


def draw(game: Game) -> None:
    """Render the selection state using input's authoritative hit boxes."""
    from .ready_room import draw as present

    present(game)
