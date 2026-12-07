"""The palette library the app loads from ``palettes/*.json``."""
import json
import re
from pathlib import Path

PALETTES = Path(__file__).resolve().parents[1] / "palettes"
HEX = re.compile(r"^#[0-9a-f]{6}$")


def test_color_combinations_library_is_well_formed():
    library = json.loads((PALETTES / "color-combinations.json").read_text())
    assert set(library) == {"name", "palettes"}
    assert library["name"] == "A Dictionary of Color Combinations"
    palettes = library["palettes"]
    assert len(palettes) == 348
    names = []
    for palette in palettes:
        assert set(palette) <= {"name", "colors", "color_names"}
        colors = palette["colors"]
        assert 2 <= len(colors) <= 4, palette
        assert all(isinstance(c, str) and HEX.match(c) for c in colors), palette
        assert len(palette["color_names"]) == len(colors), palette
        assert all(isinstance(n, str) and n for n in palette["color_names"]), palette
        assert isinstance(palette["name"], str) and palette["name"]
        names.append(palette["name"])
    assert len(set(names)) == len(names)
    assert names == [f"No. {i}" for i in range(1, 349)]
