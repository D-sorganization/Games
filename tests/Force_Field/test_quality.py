"""All quality steps are distinct. Timing a cold frame never changes a shot."""

from types import SimpleNamespace

import pytest

from games.Force_Field.src import relief
from games.shared.contracts import ContractViolation


def test_ultra_must_actually_render_every_pixel() -> None:
    import numpy as np

    from games.Force_Field.src.constants import SCREEN_HEIGHT, SCREEN_WIDTH

    cast = SimpleNamespace(
        render_scale=1,
        _get_ray_directions=lambda p: (np.ones(SCREEN_WIDTH), np.zeros(SCREEN_WIDTH)),
        cos_deltas=np.ones(SCREEN_WIDTH),
        zoom=1.0,
        eye=0.5,
        horizon=360,
    )
    view = relief.View(cast, SimpleNamespace(x=1.5, y=1.5, zoomed=False))
    assert view.depth.shape == (SCREEN_WIDTH, SCREEN_HEIGHT)


def test_budget_recovers_and_manual_quality_resets_both_backends() -> None:
    from games.Force_Field.src.breach import Breach

    cast = Breach.__new__(Breach)
    cast.render_scale = 1
    cast.world = SimpleNamespace(slow=12)
    for elapsed in [0.048] * 6 + [0.010] * 6:
        relief.record(cast, 1, elapsed)
    assert cast.slow == 0
    for _ in range(12):
        relief.record(cast, 1, 0.030)
    assert relief.resolution(cast) == 2
    for scale in [2, 4, 8, 1]:
        cast.config = SimpleNamespace(
            SCREEN_WIDTH=1280, SCREEN_HEIGHT=720, FOV=1, HALF_FOV=0.5, ZOOM_FOV_MULT=0.5
        )
        cast.set_render_scale(scale)
        assert relief.resolution(cast) == scale
        assert cast.world.slow == 0
    with pytest.raises(ContractViolation):
        cast.set_render_scale(0)
