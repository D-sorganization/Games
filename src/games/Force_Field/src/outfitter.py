"""Mission setup and weapon selection. Input shares the drawn hit boxes."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame as pg

from . import camera, crew, squad
from . import constants as cfg
from .breach_ui import AMBER, DARK, ICE, WHITE, backdrop, label, panel
from .game_session import SIGNATURE, kit
from .input_manager import TOOL_KEYS

if TYPE_CHECKING:
    from .game import Game

COMMAND = pg.Rect(182, 376, 328, 32)
ASSIST = pg.Rect(182, 329, 328, 43)
MODE = pg.Rect(910, 600, 210, 70)
DETAILS = {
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
    return cfg.SCREEN_WIDTH // 2 - 480


def slot(index: int) -> pg.Rect:
    if not 0 <= index < len(cfg.WEAPONS):
        raise ValueError("Invalid weapon slot")
    return pg.Rect(left() + 398 + index % 3 * 184, 149 + index // 3 * 37, 177, 34)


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
    if name in bag:
        bag.remove(name)
    else:
        bag.append(name)


def keyboard(game: Game, key: int) -> bool:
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
    if key in moves:
        game.arsenal_index = (index + moves[key]) % len(cfg.WEAPONS)
    elif key == pg.K_SPACE:
        toggle(game, index)
    elif key == pg.K_ESCAPE:
        game.arsenal_index = None
    else:
        return False
    return True


def pointer(game: Game, pos: tuple[int, int]) -> bool:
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
    screen = game.screen
    backdrop(screen)
    x = left()
    panel(screen, pg.Rect(x, 28, 370, 478), ICE)
    panel(screen, pg.Rect(x + 378, 28, 582, 478), AMBER)
    mode = "BREACH" if game.enhanced else "CLASSIC"
    label(
        screen,
        f"{mode}    /    SECTOR  {game.selected_start_level:02}",
        (x + 22, 46),
        (22, ICE),
    )
    label(screen, "Mission briefing", (x + 20, 74), (49, WHITE))
    from .chart import ZONES

    zone = ZONES[(game.selected_start_level - 1) % len(ZONES)]
    options = [
        ("Arena size", game.selected_map_size),
        ("Difficulty", game.selected_difficulty),
        (zone, game.selected_start_level),
        ("Lives", game.selected_lives),
    ]
    pointer_pos = pg.mouse.get_pos()
    for i, (name, value) in enumerate(options):
        rect = setting(i)
        focused = game.arsenal_index is None and i == game.setup_row

        pg.draw.rect(screen, "#1c4456" if focused else "#102437", rect, border_radius=5)
        if not focused and rect.collidepoint(pointer_pos):
            pg.draw.rect(screen, AMBER, rect, 2, border_radius=5)
        label(screen, name, (rect.x + 13, rect.y + 12), (25, WHITE))
        label(screen, f"<   {value}   >", (rect.x + 186, rect.y + 13), (23, ICE))
    pg.draw.rect(
        screen,
        "#1c4456" if ASSIST.collidepoint(pointer_pos) else "#102437",
        ASSIST,
        border_radius=5,
    )
    label(screen, "Aim assist    A / LS", (x + 35, 341), (24, WHITE))
    label(
        screen,
        "<   ON   >" if game.aim_assist else "<   OFF   >",
        (x + 208, 341),
        (24, ICE if game.aim_assist else AMBER),
    )
    if game.squad_mode:
        pg.draw.rect(screen, "#13404c", COMMAND, border_radius=5)
        label(
            screen,
            f"O / RS    Orders     ‹  {game.orders}  ›",
            (x + 35, 384),
            (22, ICE),
        )
    else:
        label(screen, "Clear the maze. Hunt the guardian.", (x + 24, 384), (21, WHITE))
    label(
        screen,
        "L    Load sector   " + game.checkpoint_status,
        (x + 24, 414),
        (21, AMBER),
    )
    camera.button(game, camera.SETUP_VIEW)
    label(screen, "WEAPONS", (x + 400, 46), (22, AMBER))
    label(screen, "Loadout", (x + 398, 74), (49, WHITE))
    weapons = kit(game)
    count = len(weapons)
    label(screen, f"{count:02}  PACKED", (x + 820, 81), (21, ICE))
    label(
        screen,
        "Tab   Switch panel      Space   Pack / remove",
        (x + 400, 120),
        (22, AMBER),
    )
    inspect = game.arsenal_index
    for i, (name, item) in enumerate(cfg.WEAPONS.items()):
        cell = slot(i)
        if game.arsenal_index is None and cell.collidepoint(pointer_pos):
            inspect = i
        packed = name in weapons
        pg.draw.rect(screen, "#123e49" if packed else "#122336", cell, border_radius=6)
        if packed:
            pg.draw.rect(screen, ICE, (cell.x, cell.y + 9, 3, 24))
        if i == game.arsenal_index:
            pg.draw.rect(screen, AMBER, cell, 3, border_radius=5)
        elif cell.collidepoint(pointer_pos):
            pg.draw.rect(screen, WHITE, cell, 1, border_radius=5)
        color = ICE if packed else WHITE
        label(screen, item["name"], (cell.x + 9, cell.y + 10), (22, color))
        key = (
            game.input_manager.get_key_name(name) if name in TOOL_KEYS else item["key"]
        )
        label(
            screen,
            key if len(key) <= 2 else "+",
            (cell.right - 21, cell.y + 10),
            (26, color),
        )
    hint = (
        DETAILS.get(list(cfg.WEAPONS)[inspect], "")
        if inspect is not None
        else "First pick starts equipped. Pistol always included."
    )
    from .armory import receiver

    choice = list(cfg.WEAPONS)[inspect] if inspect is not None else weapons[0]
    screen.blit(receiver(choice, 86), (x + 850, 443))
    label(screen, hint, (x + 400, 465), (21, ICE))
    from .wizard import SETUP

    pg.draw.rect(screen, DARK, SETUP, border_radius=6)
    pg.draw.rect(
        screen,
        AMBER if SETUP.collidepoint(pointer_pos) else ICE,
        SETUP,
        2,
        border_radius=6,
    )
    label(screen, "CONTROLS", (178, 611), (30, WHITE))
    label(screen, "F2  or  Back    Configure", (178, 643), (20, ICE))
    crew.roster(game)
    ready = pg.Rect(cfg.SCREEN_WIDTH // 2 - 250, cfg.SCREEN_HEIGHT - 120, 500, 70)
    pg.draw.rect(
        screen,
        WHITE if ready.collidepoint(pointer_pos) else ICE,
        ready,
        border_radius=6,
    )
    label(
        screen, "ENTER    /    Deploy", (ready.centerx - 105, ready.y + 21), (34, DARK)
    )
    squad = game.squad_mode
    pg.draw.rect(screen, "#13404c" if squad else DARK, MODE, border_radius=6)
    pg.draw.rect(
        screen,
        AMBER if MODE.collidepoint(pointer_pos) else ICE,
        MODE,
        2,
        border_radius=6,
    )
    label(
        screen,
        f"SQUAD   /   {len(crew.NAMES)}" if squad else "SOLO   /   1",
        (926, 612),
        (30, WHITE),
    )
    label(screen, "S  or  LB    Switch mode", (926, 644), (20, ICE))
    if squad:
        label(
            screen,
            f"F1 - F{len(crew.NAMES)}   Take point    /    F11   Quality",
            (866, 683),
            (18, ICE),
        )
    pg.display.flip()
