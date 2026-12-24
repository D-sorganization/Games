"""Registered hostiles and guardians each need a moving volumetric rig."""

import math


def test_hostiles():
    from games.Force_Field.src import bestiary, constants
    from games.Force_Field.src.bot import Bot
    from games.Force_Field.src.models import Pose

    signatures = set()
    for kind, variant in [(k, -1) for k in constants.ENEMY_TYPES] + [
        ("boss", v) for v in range(3)
    ]:
        b = Bot(4, 5, 1, kind)
        if b.is_item:
            continue
        b.variant = variant
        root = Pose([], (0, 0, 0))
        bestiary.build(root, b, 5, 80, False)
        assert len(root.parts) >= 10
        assert all(math.isfinite(x) for row in root.parts for x in row)
        key = tuple(root.parts)
        assert key not in signatures
        signatures.add(key)
        root.parts.clear()
        b.walk_animation = 1.7
        b.shoot_animation = 0.65
        bestiary.build(root, b, 18, 0, False)
        assert tuple(root.parts) != key
        root.parts.clear()
        bestiary.build(root, b, 18, 0, True)
        assert len(root.parts) < len(key)
