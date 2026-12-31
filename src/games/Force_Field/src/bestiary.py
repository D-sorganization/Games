"""Monster skeletons, authored in units of combat height. No simulation writes."""

from __future__ import annotations

from math import cos, sin
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .bot import Bot
    from .models import Pose

BONE, IRON, DARK = 0xFFE5AC, 0x59657B, 0x1C1627
# Carapace, secondary plating, bioluminescence
SKINS = {
    "zombie": (0x88AD6A, 0x60486B, 0xFEE346),
    "ice_zombie": (0xAAE6EF, 0x35419B, 0x4BEFFF),
    "ghost": (0x9FD3FD, 0x453A85, 0x5BFAEE),
    "boss": (0x98452D, 0x311E35, 0xFD773F),
    "demon": (0xB52338, 0x3C1E34, 0xFF7620),
    "dinosaur": (0x669A43, 0x1D5142, 0xFFAD29),
    "raider": (0xAB6142, 0x443E47, 0xFFB124),
    "ninja": (0x242739, 0x50133F, 0xDA4DFF),
    "sniper": (0x445463, 0x141928, 0xE42937),
    "baby_zombie": (0x7ACD97, 0x425CA4, 0xFADD52),
    "mutant_baby": (0xC160BE, 0x6F3069, 0xAEFC36),
    "minigunner": (IRON, 0x50291C, 0xFFBF3D),
    "ball": (0xDF6534, 0x392135, 0xFFBD29),
    "beast": (0x71383A, 0x372542, 0xFF8347),
    "cyber_demon": (0x733042, IRON, 0xFF2838),
    "shardback": (0x1C5364, 0x312058, 0x39FBE9),
    "manta": (0x4050AD, 0x351855, 0xFC5AFB),
    "Kilnclaw": (0xA13018, 0x32182B, 0xFF8F16),
    "The Veil": (0x7C5AAB, 0x2B1957, 0x40F7FF),
    "Briar Engine": (0x3D7350, 0x283942, 0xCBFA29),
}
RANGED = {"raider", "sniper", "minigunner", "cyber_demon", "Briar Engine"}
SPIKED = {
    "demon",
    "cyber_demon",
    "boss",
    "Kilnclaw",
    "Briar Engine",
    "beast",
    "mutant_baby",
}


def build(root: Pose, b: Bot, tick: int, timer: int, far: bool) -> None:
    from .sector import GUARDS

    k = GUARDS[b.variant] if b.variant >= 0 else b.enemy_type
    hide, plate, light = SKINS[k]
    if b.frozen:
        hide, plate, light = 0x9AEBFF, 0x65A1EA, 0xDDFFFF
    elif b.gel:
        hide, light = 0x7EC518, 0xCCFF22
        if b.saturated:
            plate = 0x467A19
    elif b.burning or b.pain_timer:
        hide, light = 0xDE4121, 0xFFBD21
    t = 0.0 if b.frozen or b.gel else tick * 0.083 + b.x * 0.3
    u = b.walk_animation
    if b.dance:
        beat = b.dance * 0.349066
        u += beat
        root = root.joint(
            0, 0, 0.082 * abs(sin(beat)), roll=0.16 * sin(beat), yaw=0.38 * cos(beat)
        )
    swing = sin(u)
    kick = b.shoot_animation
    charge = 1 - timer / b.cue_length if b.winding_up(timer) else 0
    floating = k in {"ghost", "manta", "The Veil", "ball"}
    low = k in {"shardback", "dinosaur", "beast"}
    heavy = k in SPIKED or k == "minigunner"
    infant = "baby" in k
    from . import carving

    hip = 0.46 + 0.036 * abs(swing) + 0.012 * sin(t) - 0.05 * charge
    if floating:
        hip = 0.57 + 0.066 * sin(t)
    body = root.joint(
        0,
        0,
        hip,
        yaw=0.11 * swing,
        pitch=0.28 * kick - 0.21 * charge + 0.17 * bool(b.pain_timer),
    )
    if charge or kick > 0.22:
        body.part(
            0, 0.25, 0.205, 0.045 + charge * 0.055, 0.052, 0.054, 0xFF631A, glow=2.0
        )
    if k == "ball":
        orb = body.joint(0, 0, 0, pitch=-t)
        orb.part(0, 0, 0, 0.37, 0.37, 0.37, plate)
        for j in range(8):
            ring = orb.joint(0, 0, 0, pitch=j * 0.7854)
            ring.part(0, 0.283, 0, 0.268, 0.126, 0.103, hide, 1)
            if not far:
                ring.part(0, 0.399, 0, 0.135, 0.021, 0.023, light, glow=1)
        return
    width = 0.241 if heavy or low else 0.135
    body.part(
        0,
        0,
        0.122,
        width,
        0.299 if low else 0.125,
        0.193 if low else 0.22,
        plate,
        taper=0.32,
    )
    body.part(0, 0.094, 0.179, width * 0.89, 0.067, 0.121, hide)
    body.part(0, 0.153, 0.166, 0.027, 0.032, 0.056, light, glow=0.65 + charge)
    if k in {"shardback", "dinosaur", "manta", "Briar Engine", "ice_zombie"}:
        for j in range(5):
            spine = body.joint(
                0, -0.1 - j * 0.047, 0.27 - j * 0.027, pitch=0.33 + j * 0.19
            )
            spine.part(
                0, 0, 0.071, 0.043, 0.05, 0.165 - j * 0.015, light, 2, -0.91, 0.48
            )
        if low or floating:
            tail = body
            for j in range(5):
                tail = tail.joint(
                    0,
                    -0.14,
                    0,
                    yaw=0.19 * sin(t - j * 0.63),
                    pitch=0.11 * sin(t * 0.5 - j),
                )
                r = 0.084 - 0.013 * j
                tail.part(0, -0.063, 0, r, 0.118, r, hide)
    skull = body.joint(
        0,
        0.264 if low else 0.057,
        0.247 if low else 0.386,
        pitch=0.06 * cos(t) - 0.15 * kick,
        scale=1.36 if infant else 1.15 if heavy else 0.84,
    )
    colors = hide, plate, light
    carving.shell(body, k, colors, width, far)
    carving.mask(skull, k, colors, t, far)
    visor = k in RANGED or k == "ninja"
    skull.part(0, 0, 0, 0.142, 0.125, 0.137, hide, int(visor), 0.11)
    skull.part(0, 0.106, 0.011, 0.133, 0.037, 0.056, DARK)
    if visor:
        skull.part(0, 0.112, -0.068, 0.079, 0.042, 0.046, plate, 1, -0.21)
        skull.part(0, 0.144, 0.005, 0.109, 0.011, 0.011, light, glow=1)
    else:
        skull.part(0, 0.085, -0.072, 0.105, 0.078, 0.05, DARK)
        jaw = skull.joint(
            0, 0.024, -0.086, pitch=-0.45 * charge - 0.56 * kick - 0.07 * sin(t)
        )
        jaw.part(0, 0.094, -0.024, 0.092, 0.065, 0.037, hide)
        if not far:
            for j in range(-2, 3):
                jaw.part(j * 0.031, 0.146, 0.006, 0.014, 0.014, 0.024, BONE, 2, -0.48)
    for s in (-1, 1):
        side = skull.joint(0, 0, 0, roll=-0.19 * s)
        side.part(s * 0.066, 0.138, 0, 0.038, 0.016, 0.019, light, glow=1 + charge)
        if not far:
            side.part(s * 0.071, 0.117, 0.032, 0.076, 0.034, 0.024, plate)
            if not visor:
                skull.part(s * 0.065, 0.153, -0.062, 0.021, 0.018, 0.044, BONE, 2, 0.8)
        if not far:
            if k in {
                "zombie",
                "ice_zombie",
                "mutant_baby",
                "baby_zombie",
                "beast",
                "demon",
            }:
                for i in range(4):
                    rib = body.joint(
                        0, 0.133, 0.203 - i * 0.049, roll=s * (0.38 - i * 0.26)
                    )
                    rib.part(s * 0.07, 0, 0, 0.059, 0.026, 0.014, BONE)
                skull.part(
                    s * 0.039, 0.067, 0.079, 0.033, 0.041, 0.059, plate, taper=0.4
                )
                skull.part(s * 0.065, 0.153, 0.005, 0.012, 0.006, 0.015, DARK)
            if k == "Briar Engine":
                saw = body.joint(s * 0.272, 0, 0.31, pitch=t)
                for i in range(8):
                    saw.joint(0, 0, 0, pitch=i * 0.7854).part(
                        0, 0, 0.148, 0.031, 0.05, 0.081, light, 2, -0.8, 0.49
                    )
            if k in {"The Veil", "Kilnclaw", "Briar Engine"}:
                for i in range(5):
                    halo = body.joint(
                        0, -0.18, 0.213, roll=s * (0.38 + i * 0.28 + 0.15 * sin(t))
                    )
                    halo.part(0, 0, 0.40, 0.033, 0.03, 0.15, light, 0, -0.45, 0.68)
        if k in SPIKED:
            horn = (s * 0.206, -0.036, 0.126)
            skull.link((s * 0.092, 0, 0.04), horn, 0.044, BONE, -0.24)
            skull.link(horn, (s * 0.173, 0.013, 0.227), 0.021, BONE, -0.87)
        if k == "manta":
            wing = body.joint(s * 0.09, 0, 0.12, roll=s * 0.62 * sin(t))
            wing.part(s * 0.096, 0, 0, 0.154, 0.24, 0.048, hide)
            tip = wing.joint(s * 0.197, 0, 0, roll=s * 0.63 * sin(t - 0.73))
            tip.part(s * 0.11, -0.038, 0, 0.168, 0.141, 0.028, plate)
            if not far:
                tip.link(
                    (0, 0.115, 0), (s * 0.26, -0.064, 0), 0.022, light, -0.58, glow=0.7
                )
            continue
        if floating:
            for j in range(1 if far else 3):
                strand = body.joint(
                    0.11 * s,
                    -0.093 + j * 0.079,
                    0,
                    roll=-s * 0.24,
                    pitch=0.28 * sin(t + j),
                )
                strand.part(0, 0, -0.13, 0.058, 0.044, 0.212, plate, taper=0.56)
                strand.part(
                    0, 0, -0.323, 0.033, 0.028, 0.062, light, taper=0.55, glow=0.57
                )
        else:
            for step in (-1, 1) if low else (1,):
                x = s * width * 0.62
                y = step * 0.17 if low else 0.0
                gait = step * s
                lift = max(0.0, gait * cos(u)) * 0.081 * abs(sin(u * 2))
                foot = (x * 1.16, y + gait * 0.137 * swing, 0.052 + lift)
                knee = (
                    x * 1.21,
                    y + 0.083 * step + 0.069 * gait * swing,
                    0.25 + lift * 0.67,
                )
                root.link((x, y, hip + 0.04), knee, 0.072, plate, -0.13)
                root.link(knee, foot, 0.053, hide, -0.22)
                root.part(*foot, 0.079, 0.117, 0.055, plate, 1, -0.22)
                if not far:
                    root.part(*knee, 0.078, 0.076, 0.07, plate)
        if not far and not floating:
            for i in (-1, 0, 1):
                root.part(
                    foot[0] + i * 0.041,
                    foot[1] + 0.107,
                    foot[2] - 0.019,
                    0.019,
                    0.049,
                    0.021,
                    BONE,
                )
            for j in range(3):
                body.part(
                    0.116 * s, -0.102, 0.20 - j * 0.064, 0.052, 0.026, 0.042, hide
                )
        if low:
            if k == "beast":
                body.part(0.213 * s, 0.091, 0.201, 0.117, 0.19, 0.158, hide)
            continue
        if not far and k in SPIKED:
            for i in range(3):
                barb = body.joint(
                    0.235 * s, 0.092 - i * 0.077, 0.278, roll=s * (0.57 + i * 0.26)
                )
                barb.part(0, 0, 0.105, 0.039, 0.037, 0.128, BONE, 2, -0.92)
        armed = k in RANGED and (s == 1 or heavy)
        reach = 0.16 * s * swing if not armed else -0.12 * kick
        hand = (
            s * (width + 0.056),
            0.216 + reach,
            0.182 if armed else -0.094 + charge * 0.16,
        )
        elbow = (s * (width + 0.085), reach, 0.044)
        shoulder = (s * width, 0.0, 0.26)
        body.link(shoulder, elbow, 0.055, hide, -0.19)
        body.part(
            *shoulder, width * 0.51, width * 0.65, width * 0.57, plate, int(heavy)
        )
        body.link(elbow, hand, 0.042, plate, 0.16)
        body.part(*hand, 0.057, 0.06, 0.063, hide)
        if armed:
            cannon = body.joint(*hand, pitch=0.20 * kick, roll=t * 4 * kick)
            radius = 0.092 if heavy else 0.041
            end = 0.37 if k == "sniper" else 0.22
            cannon.link((0, -0.18, 0), (0, end, 0), radius, IRON)
            cannon.link((0, end, 0), (0, end + 0.014, 0), radius * 0.73, DARK)
            cannon.link(
                (0, end, 0), (0, end + 0.016, 0), radius * 0.45, light, glow=0.32 + kick
            )
            if not far:
                for j in range(5):
                    pipe = cannon.joint(0, 0, 0, roll=j * 1.257)
                    pipe.link(
                        (radius, 0, 0), (radius, end * 0.94, 0), radius * 0.24, plate
                    )
        elif not far or k == "Kilnclaw":
            for j in (-1, 0, 1):
                claw = body.joint(*hand, pitch=-0.27 + j * 0.44)
                claw.link(
                    (0, 0.031, 0),
                    (s * 0.018, 0.205 if heavy else 0.122, 0),
                    0.018,
                    BONE,
                    -0.75,
                )
        if not far and (b.burning or b.gel):
            for j in range(3):
                body.part(
                    0.115 * s,
                    0.127,
                    0.26 - j * 0.08,
                    0.041,
                    0.034,
                    0.079,
                    light,
                    taper=0.57,
                    glow=0.47,
                )
