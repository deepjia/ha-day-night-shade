"""Geometry in percent from the sill. The divider must stay above the hem."""

from math import isfinite

MODES = {
    "en": ("Night", "Mixed", "Day", "Partial", "Fully open", "Custom"),
    "zh": ("夜帘", "混合", "日帘", "半开", "全开", "自定义"),
}


def percent(value):
    if isinstance(value, bool):
        raise ValueError("Invalid percentage")
    value = float(value)
    if not isfinite(value) or not 0 <= value <= 100:
        raise ValueError("Percentage outside 0–100")
    return round(value)


def axis(value, inverted):
    value = percent(value)
    return 100 - value if inverted else value


def measured(bottom, middle, fallback):
    if bottom == 100 or middle is None:
        return fallback
    return max(0, round(100 * (middle - bottom) / (100 - bottom)))


def plan(current, opening, shade):
    """Order commands to leave clearance without a detour via all-day."""
    middle = round(opening + (100 - opening) * shade / 100)
    moves = [("middle", middle)]
    if current != opening:
        moves.insert(0 if opening < current else 1, ("bottom", opening))
    return moves


def preset(index, vent, mixed=50):
    return ((0, 100), (0, mixed), (0, 0), (vent, 0), (100, None))[index]


def mode(opening, shade, vent, mixed=50):
    if opening >= 98:
        return 4
    if abs(opening - vent) <= 2 and shade <= 2:
        return 3
    if opening <= 2:
        for index, target in enumerate((100, mixed, 0)):
            if abs(shade - target) <= 2:
                return index
    return 5
