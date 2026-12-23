import pytest

from games.Force_Field.src.salvage import item


@pytest.mark.parametrize(
    "name", ["health_pack", "bomb_item", "ammo_box", "pickup_shotgun", "pickup_freezer"]
)
def test_all_pickups_have_a_visible_marker(name):
    caption, color = item(name)
    assert caption and max(color) > 200


def test_unknown_item_rejected():
    with pytest.raises(ValueError):
        item("pickup_missing")
