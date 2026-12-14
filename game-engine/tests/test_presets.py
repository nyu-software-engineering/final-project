import pytest

from engine.presets import PRESETS
from engine.validate import validate_sliders


@pytest.mark.parametrize("preset", PRESETS, ids=lambda preset: preset["name"])
def test_preset_is_a_valid_bot(preset):
    assert validate_sliders(preset["sliders"]) == preset["sliders"]
    assert 1 <= len(preset["name"]) <= 30
    assert preset["description"]


def test_preset_names_are_unique():
    names = [preset["name"] for preset in PRESETS]
    assert len(names) == len(set(names))
