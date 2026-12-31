"""Run PYTHONPATH=src python -m games.Force_Field.contact_sheet."""

import os
from pathlib import Path

import pygame as pg

from games.shared.sound_manager_base import NullSoundManager

from .src import breach_ui, camera, crew, rig
from .src.constants import WEAPONS
from .src.game import Game

KIT = (
    "rifle",
    "laser",
    "polesaw",
    "slimer",
    "boozer",
    "hive",
    "snot",
    "diaper",
    "lightning",
    "bands",
    "magnet",
    "prism",
)
ACTIONS = (
    "crouch",
    "dash",
    "shield",
    "stride",
    "jump",
    "fire",
    "recoil",
    "hit",
    "death",
)


def render(game: Game, view: str, name: str) -> pg.Surface:
    p = game.player
    p.current_weapon = name if name in KIT else "rifle"
    p.crouched = name == "crouch"
    p.dash_active = name == "dash"
    p.shield_active = name == "shield"
    p.is_moving = name == "stride"
    p.bob_phase = 0.99 if p.is_moving else 0
    p.elevation = 0.36 if name == "jump" else 0
    p.damage_flash_timer = int(name == "hit")
    p.alive = name != "death"
    p.last_fired = "rifle"
    p.shoot_timer = (
        WEAPONS["rifle"]["cooldown"] - 4 * int(name == "recoil")
        if name in ("fire", "recoil")
        else 0
    )
    game.screen.fill("#162b40")
    for y in range(265, 720, 50):
        pg.draw.line(game.screen, "#1d374c", (0, y), (1280, y))
    if view == "first":
        breach_ui.viewmodel(game)
        rect = pg.Rect(570, 317, 710, 403)
    else:
        if name in ACTIONS and rig.select(p) != name:
            raise ValueError(name)
        camera.draw(game)
        rect = pg.Rect(168, 186, 635, 534)
    return game.screen.subsurface(rect)


def generate(out: Path) -> None:
    os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    pg.init()
    game = Game(NullSoundManager())
    game.start_game()
    rig.validate()
    out.mkdir(parents=True, exist_ok=True)
    for view, names in (("first", KIT), ("third", KIT), ("actions", ACTIONS)):
        sheet = pg.Surface((324 * len(names), 300 * len(crew.NAMES)))
        sheet.fill("#081627")
        for row, hero in enumerate(crew.NAMES):
            game.hero = hero
            for col, name in enumerate(names):
                frame = render(game, view, name)
                tile = pg.transform.smoothscale(
                    frame, (320, round(320 * frame.get_height() / frame.get_width()))
                )
                pos = col * 324, row * 300
                sheet.blit(tile, (pos[0], pos[1] + 298 - tile.get_height()))
                breach_ui.label(
                    sheet,
                    f"{hero}   /   {name}",
                    (pos[0] + 10, pos[1] + 7),
                    (23, breach_ui.ICE),
                )
        pg.image.save(sheet, str(out / f"{view}.png"))


if __name__ == "__main__":
    generate(Path("docs/force-field"))
