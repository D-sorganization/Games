"""Receiver coordinates in metres. The trigger hand is the origin, +Y down range."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any

from .models import Pose, Vec

if TYPE_CHECKING:
    from .game import Game

STEEL, RUBBER, ALLOY, BRASS = 0x545F70, 0x151824, 0x9DA9AE, 0xDE8427
# Casing, emitter, barrel length, bore radius
STOCK = {
    "pistol": (STEEL, 0xFFBB64, 0.21, 0.018),
    "rifle": (0x384352, 0xFF9212, 0.51, 0.021),
    "shotgun": (0x7F3725, BRASS, 0.54, 0.026),
    "minigun": (0x373540, 0xF34317, 0.5, 0.069),
    "plasma": (0x4AB9BA, 0x38FFFF, 0.38, 0.041),
    "pulse": (ALLOY, 0x895BFF, 0.44, 0.036),
    "laser": (0xB52639, 0xFF3843, 0.52, 0.018),
    "rocket": (0x4E6142, BRASS, 0.49, 0.073),
    "bfg": (0x43764F, 0x8AFF11, 0.46, 0.084),
    "flamethrower": (0xB33A17, 0xFF9414, 0.48, 0.027),
    "freezer": (0xCBD7E1, 0x4FE7FF, 0.46, 0.047),
    "slimer": (0x216962, 0x82FF14, 0.43, 0.053),
    "c4": (0x637343, 0xFF3E32, 0.14, 0.031),
    "blower": (0xF1640E, BRASS, 0.58, 0.065),
    "polesaw": (0xEA7D21, 0xEEF843, 0.87, 0.023),
    "boozer": (0xEBBB83, 0x7AF123, 0.33, 0.052),
    "hive": (BRASS, 0xFADB37, 0.369, 0.065),
    "snot": (0x2798CF, 0xADFF39, 0.385, 0.058),
    "diaper": (0xACDDEF, 0xED78BB, 0.38, 0.057),
    "lightning": (0x2265A9, 0x72FAFF, 0.415, 0.028),
    "bands": (0xBE7137, 0xF66236, 0.35, 0.019),
    "magnet": (0xC93234, 0x7AD2FF, 0.42, 0.029),
    "prism": (0x6B52B0, 0xFF86F7, 0.41, 0.032),
}


def dog(g: Pose, beat: float) -> None:
    """Boozer looks back towards the carrier."""
    fur = 0xD9A46B
    g.part(0, 0.164, 0, 0.111, 0.19, 0.107, fur)
    g.part(0, 0.061, 0, 0.116, 0.026, 0.11, 0xD82C32)
    g.part(0, 0.333, 0.051, 0.022, 0.034, 0.022, RUBBER)
    head = g.joint(0, 0.003, 0.059, roll=0.10 * math.sin(beat))
    head.part(0, 0, 0, 0.123, 0.093, 0.102, fur)
    head.part(0, -0.029, 0.026, 0.026, 0.07, 0.077, 0xFFE2CD)
    for s in (-1, 1):
        ear = head.joint(s * 0.088, 0, 0.089, roll=s * (0.26 + 0.05 * math.sin(beat)))
        ear.part(0, 0, 0, 0.047, 0.026, 0.091, RUBBER)
        ear.part(0, -0.016, 0, 0.032, 0.016, 0.072, 0xBA7871)
        head.part(s * 0.062, -0.059, 0.007, 0.054, 0.033, 0.064, 0x513C3C)
        head.part(s * 0.059, -0.088, 0.012, 0.021, 0.016, 0.023, RUBBER)
        head.part(s * 0.059, -0.101, 0.021, 0.006, 0.004, 0.006, ALLOY, glow=1)
        head.part(s * 0.026, -0.093, -0.029, 0.039, 0.037, 0.034, 0x372C31)
        for y in (0.09, 0.262):
            g.part(0.078 * s, y, -0.079, 0.039, 0.038, 0.076, fur)
    head.part(0, -0.126, -0.012, 0.029, 0.017, 0.018, RUBBER)
    head.part(0, -0.099, -0.064, 0.016, 0.018, 0.023 + 0.006 * math.sin(beat), 0xFF8494)


def equip(
    p: Pose, name: str, tick: int, kick: float, dip: float, far: bool = False
) -> Vec:
    shell, light, length, r = STOCK[name]
    g = p.joint(0, -0.033 * kick, 0.061, pitch=kick * 0.043)
    tip = g.point(0, length, 0)
    if name == "boozer":
        dog(g, tick * 0.13)
        return tip
    p.part(0, -0.011, -0.012, 0.023, 0.036, 0.072, RUBBER, 1)
    if name == "c4":
        for s in (-1, 1):
            g.part(0.039 * s, 0.058, 0, 0.038, 0.086, 0.04, shell, 1)
            g.part(0.039 * s, 0.058, 0, 0.014, 0.09, 0.043, RUBBER, 1)
        g.part(0, 0.043, 0.048, 0.045, 0.045, 0.01, STEEL, 1)
        for i in range(4):
            g.part(
                -0.026 + 0.017 * i,
                0.04,
                0.061,
                0.006,
                0.018,
                0.002,
                light,
                1,
                glow=(tick // 6 + i) % 2,
            )
        return tip
    g.part(0, 0.07, 0, max(0.037, r), 0.119, max(0.044, r), shell, 1)
    g.link((0, 0.096, 0), (0, length, 0), r, RUBBER)
    g.link((0, length - 0.055, 0), (0, length + 0.003, 0), r * 1.16, STEEL)
    g.link((0, length, 0), (0, length + 0.006, 0), r * 0.76, light, glow=0.5)
    g.part(0, 0.092, -0.068 - 0.123 * dip, 0.028, 0.042, 0.048, STEEL, 1)
    if far:
        return tip
    h = max(0.044, r)
    g.part(0, 0.042, h, 0.029, 0.086, 0.006, RUBBER, 1)
    for i in range(5):
        g.part(0, -0.034 + 0.021 * i, h + 0.005, 0.027, 0.006, 0.005, STEEL, 1)
    for s in (-1, 1):
        g.part(max(r, 0.037) * s, 0.046, 0, 0.005, 0.071, 0.014, RUBBER, 1)
        g.part(
            max(r, 0.037) * s * 1.09, 0.043, 0, 0.004, 0.055, 0.005, light, 1, glow=0.7
        )
        g.part(0.021 * s, -0.05, 0.01, 0.007, 0.003, 0.007, ALLOY)

    width = max(r, 0.037)
    # Breech plate, inset capacitor, rails, screws and segmented heat vents.
    back = g.joint(0, -0.045, 0, scale=width)
    back.part(0, 0, 0, 1.035, 0.24, 1.079, STEEL, 1)
    back.part(0, -0.21, 0, 0.922, 0.138, 0.918, RUBBER, 1)
    back.part(0, -0.35, 0, 0.61, 0.066, 0.37, 0x273740, 1)
    for i in range(5):
        back.part(-0.42 + i * 0.21, -0.42, 0, 0.07, 0.024, 0.18, light, 1, glow=0.7)
    for s in (-1, 1):
        for j in (-1, 1):
            back.link(
                (s * 0.726, -0.32, j * 0.67), (s * 0.726, -0.38, j * 0.67), 0.099, ALLOY
            )
        g.part(width * s, 0.067, -0.029, 0.008, 0.111, 0.012, RUBBER, 1)
        for i in range(6):
            vent = g.joint(s * width, 0.009 + i * 0.022, 0.023, pitch=0.46)
            vent.part(0, 0, 0, 0.004, 0.005, 0.009, STEEL, 1)
    if name in ("rifle", "laser", "shotgun", "minigun", "rocket", "bfg"):
        g.part(0, -0.085, -h * 0.75, width * 0.73, 0.073, 0.024, RUBBER, 1)
        g.part(0, -0.15, -h * 0.87, width * 0.84, 0.031, 0.041, STEEL, 1)
        for j in range(4):
            g.part(
                0, -0.15 + j * 0.015, -h * 0.49, width * 0.83, 0.004, 0.008, RUBBER, 1
            )
    if name in ("laser", "rifle"):
        for y in (0.025, 0.138):
            g.link((0, y, 0.09), (0, y + 0.011, 0.09), 0.029, STEEL)
            g.link((0, y + 0.011, 0.09), (0, y + 0.015, 0.09), 0.029, light, glow=0.4)
        for s in (-1, 1):
            g.link(
                (s * 0.029, 0.13, 0.028), (s * 0.029, 0.46, 0.028), 0.009, light, glow=1
            )
        for j in range(4):
            y = 0.163 + j * 0.079
            g.link((0, y, 0), (0, y + 0.021, 0), 0.049, RUBBER)
            g.link((0, y, 0), (0, y + 0.007, 0), 0.051, STEEL)
    if name in ("rocket", "bfg", "minigun"):
        drum = g.joint(-0.086, 0.059, 0.019, pitch=kick * 0.45, roll=1.571)
        drum.part(0, 0, 0, 0.069, 0.069, 0.044, RUBBER, 2)
        for i in range(10):
            link = drum.joint(0, 0, 0, yaw=i * 0.628)
            link.part(
                0.07,
                0,
                0,
                0.012,
                0.017,
                0.034,
                BRASS if name == "minigun" else STEEL,
                2,
            )
            link.part(0.07, 0, -0.021, 0.013, 0.018, 0.006, light, 2, glow=0.5)
    if name == "flamethrower":
        for y in (0.043, 0.13, 0.208):
            g.link((-0.061, y, -0.01), (-0.061, y + 0.013, -0.01), 0.042, STEEL)
    if name in ("diaper", "snot"):
        for j in range(4):
            g.part(
                0,
                0.091 + j * 0.039,
                0.048,
                0.066,
                0.035,
                0.034,
                0xFCF0DA if name == "diaper" else light,
            )
    if name == "lightning":
        for i in range(7):
            g.part(
                0.046,
                0.216,
                0.024 * i,
                0.052 - 0.004 * i,
                0.052 - 0.004 * i,
                0.007,
                BRASS,
                2,
            )
        g.part(0.046, 0.216, 0.17, 0.032, 0.032, 0.032, light, glow=1)
    if name in {"rifle", "laser", "freezer"}:
        g.part(0, 0.078, h + 0.021, 0.018, 0.044, 0.017, STEEL, 1)
        for y, rad, col in (
            (0.019, 0.025, RUBBER),
            (0.015, 0.021, ALLOY),
            (0.013, 0.018, 0x132B40),
        ):
            g.link((0, y, h + 0.046), (0, 0.187, h + 0.046), rad, col)
        g.part(0, 0.011, h + 0.046, 0.003, 0.003, 0.003, light, glow=1)
    if name == "pistol":
        g.part(0, 0.06 - 0.041 * kick, 0.032, 0.038, 0.123, 0.016, STEEL, 1)
        for s in (-1, 1):
            g.part(s * 0.021, -0.036, 0.058, 0.006, 0.014, 0.009, ALLOY, 1)
    elif name == "shotgun":
        g.link((0, 0.13, -0.05), (0, 0.49, -0.05), 0.021, STEEL)
        for j in range(7):
            y = 0.209 + j * 0.017 - 0.089 * kick
            g.link((0, y, -0.05), (0, y + 0.014, -0.05), 0.036, shell)
    elif name == "minigun":
        drum = g.joint(0, 0, 0, roll=0.28 * tick)
        for j in range(6):
            barrel = drum.joint(0, 0, 0, roll=j * 1.0472)
            barrel.link((0, 0.093, 0.066), (0, 0.54, 0.066), 0.018, ALLOY)
        for y in (0.2, 0.41):
            g.link((0, y, 0), (0, y + 0.039, 0), 0.089, STEEL)
    elif name == "hive":
        for j in range(9):
            y = 0.032 * j + 0.049
            g.link(
                (0, y, 0),
                (0, y + 0.034, 0),
                0.139 - 0.004 * (j - 4) ** 2,
                BRASS if j % 2 else 0xFFBE22,
            )
        g.part(-0.087, 0.115, 0.062, 0.034, 0.042, 0.036, RUBBER)
    elif name == "polesaw":
        blade = g.joint(0, 0.754, 0.034, roll=-0.47, pitch=0.55)
        blade.part(0, 0, 0, 0.018, 0.19, 0.063, RUBBER)
        blade.part(0, 0, 0, 0.022, 0.182, 0.052, ALLOY)
        for i in range(24):
            a = i * math.tau / 24 + tick * 0.15
            blade.part(
                0,
                0.19 * math.sin(a),
                0.063 * math.cos(a),
                0.021,
                0.013,
                0.009,
                STEEL,
                1,
            )
        tip = blade.point(0, 0.19, 0)
    elif name in {"magnet", "bands"}:
        for s in (-1, 1):
            g.link((0, 0.132, 0), (s * 0.096, 0.191, 0), 0.026, shell)
            g.link((s * 0.096, 0.181, 0), (s * 0.096, length, 0.047), 0.028, shell)
            g.part(s * 0.096, length, 0.047, 0.031, 0.029, 0.035, ALLOY, 1)
            if name == "bands":
                for j in range(6):
                    g.link(
                        (s * 0.096, length, 0.029 + j * 0.011),
                        (0, 0.05 + 0.21 * kick, 0.045),
                        0.004,
                        (light, BRASS, 0x83E953)[j % 3],
                    )
    elif name in {"blower", "flamethrower", "rocket"}:
        for j in range(7):
            y = 0.057 + 0.022 * j
            g.link((0, y, 0), (0, y + 0.016, 0), h * 1.27, RUBBER if j % 2 else shell)
        if name == "blower":
            g.link((0, 0.208, 0), (0, 0.56, 0), 0.058, STEEL, -0.29)
        else:
            g.part(-0.059, 0.132, -0.012, 0.036, 0.141, 0.037, shell)
    elif name not in {"rifle", "laser"}:
        for j in range(5):
            y = 0.144 + 0.037 * j
            g.link(
                (0, y, 0),
                (0, y + 0.035, 0),
                r * 1.22,
                light,
                glow=0.47 + 0.26 * math.sin(tick * 0.21 + j),
            )
            g.link((0, y, 0), (0, y + 0.011, 0), r * 1.37, STEEL)
        if name in {"snot", "slimer", "lightning", "diaper", "prism"}:
            jar = g.joint(-0.056, 0.126, 0.039, roll=-0.48)
            jar.part(0, 0, 0.048, 0.044, 0.044, 0.084, light, glow=0.42)
            jar.part(0, 0, 0.102, 0.027, 0.027, 0.035, ALLOY, 2)
            jar.part(0, 0, 0.137, 0.029, 0.029, 0.007, RUBBER, 2)
            for z in (-0.012, 0.078):
                jar.part(0, 0, z, 0.046, 0.046, 0.007, STEEL, 2)
            for j in range(5):
                a = j * 1.26 + tick * 0.076
                jar.part(
                    0.041 * math.cos(a),
                    0.041 * math.sin(a),
                    0.046 + 0.031 * math.sin(a * 2),
                    0.007,
                    0.007,
                    0.009,
                    0xDDFFFF,
                    glow=0.76,
                )
    return tip


SLEEVES = {
    "Dayna": 0x252939,
    "Jasper": 0x424B47,
    "Jens": 0x292627,
    "Dieter": 0x243855,
    "William": 0xF8E2BE,
    "Claire": 0x99DCEE,
    "Opa": 0xBAA882,
    "Oma": 0xB31B2E,
    "Ezri": 0xD1243C,
    "Zac": 0x1D98D9,
}


def action(game: Game) -> tuple[float, float]:
    from .constants import WEAPONS
    from .motion import kick

    p = game.player
    state = p.weapon_state[p.current_weapon]
    length = WEAPONS[p.current_weapon].get("reload_time", 60)
    dip = (
        math.sin(math.pi * state["reload_timer"] / max(1, length))
        if state["reloading"]
        else 0.0
    )
    return kick(p), dip


def carry(root: Pose, game: Game) -> Vec:
    p = game.player
    name = p.current_weapon
    force, dip = action(game)
    x = 0.157 + max(-0.022, min(0.022, p.sway_amount * 0.25))
    z = -0.221 - 0.053 * dip + 0.005 * math.sin(p.bob_phase)
    gun = root.joint(
        x,
        0.485 - 0.001 * force,
        z,
        0.317 + 0.32 * dip,
        0.08 + 0.004 * force - 0.35 * dip,
        0.63 * dip,
        scale=0.584 if name == "boozer" else 0.864,
    )
    muzzle = equip(gun, name, game.game_map.terrain.clock, force / 27, dip)
    for s in (-1, 1):
        left = s < 0
        y = 0.194 - 0.079 * dip if left else -0.012
        if name in ("c4", "pistol") and left:
            y = 0.07
        hand = gun.point(s * 0.033, y, -0.008 if left else 0.0)
        material = STEEL if game.hero == "Zac" and not left else 0xE4A27F
        elbow = (s * 0.261, 0.183, -0.29)
        wrist = (hand[0] + s * 0.026, hand[1] - 0.061, hand[2] - 0.027)
        cloth = SLEEVES[game.hero]
        if game.hero in ("Dieter", "Jasper", "Jens", "Oma", "Ezri"):
            mid = (
                (elbow[0] + wrist[0]) * 0.5,
                (elbow[1] + wrist[1]) * 0.5,
                (elbow[2] + wrist[2]) * 0.5,
            )
            root.link(elbow, mid, 0.064, cloth, -0.09)
            root.link(mid, wrist, 0.049, material, -0.2)
        else:
            root.link(elbow, wrist, 0.057, cloth, -0.18)
        root.link(wrist, hand, 0.037, material)
        root.part(*hand, 0.036, 0.052, 0.044, material)
        root.part(*wrist, 0.049, 0.044, 0.046, RUBBER)
        if left:
            band = root.joint(*wrist, yaw=-0.51, pitch=0.23)
            band.part(0, -0.025, 0, 0.053, 0.024, 0.051, RUBBER, 1)
            band.part(0, -0.026, 0.048, 0.034, 0.031, 0.009, STEEL, 1)
            band.part(0, -0.026, 0.056, 0.029, 0.026, 0.005, RUBBER, 1)
            for i in range(5):
                band.part(
                    -0.018 + i * 0.009,
                    -0.026,
                    0.061,
                    0.003,
                    0.017,
                    0.001,
                    0x32DDED,
                    1,
                    glow=0.7,
                )
        for j in range(4):
            gun.part(
                s * 0.038, y + 0.036 - 0.019 * j, 0.013, 0.016, 0.011, 0.026, material
            )
        gun.part(s * 0.047, y - 0.01, 0.031, 0.018, 0.037, 0.014, material)
    return muzzle


def foreground(game: Game, world: Any) -> None:
    """Use a private depth pass so nearby walls never clip the hands."""
    from .motion import discharge

    root = Pose([], (0.0, 0.0, 0.0))
    x, y, z = carry(root, game)
    world.actors.compose(
        world, game.screen, root.parts, max(0.0, action(game)[0] * 0.034)
    )
    discharge(game, round(640 + 720 * x / y), round(360 - 720 * z / y), 1.0)
    if game.player.current_weapon == "boozer" and game.combat_system.gas.flash > 15:
        from . import firelight

        firelight.flare(game.screen, 506, 485, 16, firelight.HOT)
