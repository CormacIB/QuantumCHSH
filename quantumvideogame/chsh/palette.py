"""One shared colour palette so every screen looks like the same game."""
from __future__ import annotations

Color = tuple[int, int, int]

INK: Color = (26, 28, 44)        # outlines, darkest
DEEP: Color = (16, 20, 38)
PLUM: Color = (93, 39, 93)
RED: Color = (177, 62, 83)
ORANGE: Color = (239, 125, 87)
YELLOW: Color = (255, 205, 117)
LIME: Color = (167, 240, 112)
GREEN: Color = (56, 183, 100)
TEAL: Color = (37, 113, 121)
NAVY: Color = (41, 54, 111)
BLUE: Color = (59, 93, 201)
SKY: Color = (65, 166, 246)
CYAN: Color = (115, 239, 247)
WHITE: Color = (244, 244, 244)
SILVER: Color = (148, 176, 194)
SLATE: Color = (86, 108, 134)
STEEL: Color = (51, 60, 87)
PINK: Color = (255, 132, 164)
MAGENTA: Color = (214, 92, 214)
SAND: Color = (226, 192, 140)
SAND_DARK: Color = (184, 146, 104)
SAND_DEEP: Color = (140, 108, 88)

# Professor Ink
OCTO: Color = (236, 110, 118)
OCTO_DARK: Color = (184, 66, 92)
OCTO_LIGHT: Color = (255, 170, 152)
SUCKER: Color = (255, 214, 196)

# Sea water from the surface down, one palette per realm.
SEA_CLASSICAL: tuple[Color, ...] = (
    (64, 140, 196), (52, 118, 180), (44, 98, 162), (38, 80, 142), (32, 64, 122), (28, 50, 102),
)
SEA_QUANTUM: tuple[Color, ...] = (
    (58, 40, 110), (48, 34, 98), (40, 28, 86), (32, 24, 74), (26, 20, 62), (20, 16, 50),
)


def mix(a: Color, b: Color, t: float) -> Color:
    """Blend from a (t = 0) to b (t = 1)."""
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
    )
