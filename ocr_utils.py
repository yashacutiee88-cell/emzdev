"""OCR utilities for reading in-game text (resources, trophies, etc.)."""

import re
import cv2
import numpy as np

try:
    import easyocr
    _READER = None

    def _get_reader():
        global _READER
        if _READER is None:
            _READER = easyocr.Reader(["en"], gpu=False)
        return _READER

except ImportError:
    easyocr = None

    def _get_reader():
        return None


def read_text_from_region(
    image, x: int, y: int, w: int, h: int, preprocess: bool = True,
) -> str:
    """Extract text from a region of an image using EasyOCR."""
    if _get_reader() is None:
        return ""

    roi = image[y : y + h, x : x + w]
    if preprocess:
        if len(roi.shape) == 3:
            roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        roi = cv2.threshold(roi, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]

    results = _get_reader().readtext(roi, detail=0)
    return " ".join(results).strip()


def parse_resource_value(text: str) -> int:
    """Parse a resource string like '1,234,567' or '1.2M' into an integer."""
    text = text.replace(",", "").replace(" ", "").strip()
    text = text.upper()

    multipliers = {"K": 1_000, "M": 1_000_000, "B": 1_000_000_000}
    for suffix, mult in multipliers.items():
        if text.endswith(suffix):
            try:
                return int(float(text[:-1]) * mult)
            except ValueError:
                return 0
    try:
        return int(re.sub(r"[^\d]", "", text))
    except ValueError:
        return 0


# Loot reading regions (for 1600x900 resolution)
LOOT_REGIONS = {
    "gold":       (80, 70, 180, 30),
    "elixir":     (80, 110, 180, 30),
    "dark_elixir": (80, 150, 180, 30),
    "trophies":   (80, 190, 120, 30),
}

# Attack result loot regions
ATTACK_RESULT_REGIONS = {
    "gold":       (510, 295, 200, 35),
    "elixir":     (510, 340, 200, 35),
    "dark_elixir": (510, 385, 200, 35),
    "trophies":   (510, 430, 150, 35),
}


def read_loot(screenshot, attack_search: bool = True) -> dict[str, int]:
    """Read loot values from a screenshot."""
    regions = LOOT_REGIONS if attack_search else ATTACK_RESULT_REGIONS
    loot = {}
    for resource, (x, y, w, h) in regions.items():
        text = read_text_from_region(screenshot, x, y, w, h)
        loot[resource] = parse_resource_value(text)
    return loot


def read_trophy_count(screenshot) -> int:
    """Read the player's current trophy count."""
    text = read_text_from_region(screenshot, 20, 50, 120, 25)
    return parse_resource_value(text)
