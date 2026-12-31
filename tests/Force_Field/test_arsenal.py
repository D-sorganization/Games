"""Every registered weapon needs a unique, animated solid with a muzzle."""

from math import isfinite

from games.Force_Field.src.constants import WEAPONS
from games.Force_Field.src.models import Pose


def test_equipment():
    from games.Force_Field.src.arsenal import equip

    rigs = set()
    for name in WEAPONS:
        frame = Pose([], (0, 0, 0))
        muzzle = equip(frame, name, 12, 0, 0)
        assert muzzle[1] > 0
        assert all(isfinite(x) for part in frame.parts for x in part)
        key = tuple(frame.parts)
        assert len(key) >= 8 and key not in rigs
        rigs.add(key)
        frame.parts.clear()
        equip(frame, name, 20, 0.9, 0.2)
        assert key != tuple(frame.parts), name
