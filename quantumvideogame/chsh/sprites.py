"""Alice, Bob and the cards they hold. All pixel art is drawn from text grids."""
from __future__ import annotations

import math
import random

import pygame

from . import pixelfont
from .palette import (
    BLUE, INK, NAVY, ORANGE, PINK, PLUM, RED, SILVER, SKY, WHITE, YELLOW, Color,
)

# ----------------------------------------------------------------------------
# Diver grids: 16 wide, 21 tall, drawn at double size.
#   o outline   G glass   g glass glint   h hair   s skin   e eye   c cheek
#   w mouth     r ribbon  y brass collar  m suit   M suit shade  b glove/boot
# ----------------------------------------------------------------------------
_ALICE_HEAD = [
    "....oooooooo....",
    "..ooGGGGGGGGoo..",
    ".oGggGGGGGGGGGo.",
    ".oGgGGhhhhrrGGo.",
    "oGGGhhhhhhhrrGGo",
    "oGGhhhhhhhhhhGGo",
    "oGGhsssssssshGGo",
    "oGGhsesssseshGGo",
    "oGGhsesssseshGGo",
    "oGGhcsswwsschGGo",
    ".oGhsssssssshGo.",
    ".oGGhsssssshGGo.",
    "..ooGGGGGGGGoo..",
]
_BOB_HEAD = [
    "....oooooooo....",
    "..ooGGGGGGGGoo..",
    ".oGggGGGGGGGGGo.",
    ".oGgGGhhhhGGGGo.",
    "oGGGhhhhhhhhGGGo",
    "oGGhhsssssshhGGo",
    "oGGssssssssssGGo",
    "oGGssessssessGGo",
    "oGGssessssessGGo",
    "oGGsssswwssssGGo",
    ".oGGssssssssGGo.",
    ".oGGGssssssGGGo.",
    "..ooGGGGGGGGoo..",
]
_BODY = [
    "...oyyyyyyyyo...",
    "..ommmmmmmmmmo..",
    ".obmmmMmmMmmmbo.",
    ".obmmmmmmmmmmbo.",
    "..ommmmmmmmmmo..",
    "..ommmmoommmmo..",
    "..obbbo..obbbo..",
    "..oooo....oooo..",
]
_EYE_ROWS = (7, 8)
_MOUTH_ROW = 9

_GLASS: Color = (126, 196, 226)
_ALICE_COLORS: dict[str, Color] = {
    "o": INK, "G": _GLASS, "g": WHITE, "h": (226, 110, 70), "s": (255, 216, 176),
    "e": INK, "c": PINK, "w": (168, 66, 78), "r": PINK, "y": YELLOW,
    "m": RED, "M": PLUM, "b": WHITE,
}
_BOB_COLORS: dict[str, Color] = {
    "o": INK, "G": _GLASS, "g": WHITE, "h": (52, 40, 60), "s": (198, 138, 98),
    "e": INK, "c": (198, 138, 98), "w": (120, 58, 62), "r": _GLASS, "y": YELLOW,
    "m": BLUE, "M": NAVY, "b": SILVER,
}


def from_grid(rows: list[str], colors: dict[str, Color], double: bool = True) -> pygame.Surface:
    """Build a sprite from a text grid ('.' is transparent)."""
    width = len(rows[0])
    assert all(len(r) == width for r in rows), "sprite rows must be the same width"
    surf = pygame.Surface((width, len(rows)), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                surf.set_at((x, y), colors[ch])
    return pygame.transform.scale(surf, (width * 2, len(rows) * 2)) if double else surf


def _swap(row: str, old: str, new: str) -> str:
    return row.replace(old, new)


def _widen_eyes(row: str) -> str:
    """Turn each single-pixel eye into a two-pixel squint (for the 'ouch' face)."""
    left = row.index("e")
    right = row.rindex("e")
    chars = list(row)
    chars[left + 1] = "e"
    chars[right - 1] = "e"
    return "".join(chars)


def _diver_frames(head: list[str], colors: dict[str, Color]) -> dict[str, pygame.Surface]:
    top, bottom = _EYE_ROWS
    blink = list(head)
    blink[top] = _swap(head[top], "e", "s")
    ouch = list(blink)
    ouch[bottom] = _widen_eyes(head[bottom])
    happy = list(blink)
    happy[top] = head[top]
    happy[bottom] = _swap(head[bottom], "e", "s")
    happy[_MOUTH_ROW] = head[_MOUTH_ROW].replace("sww", "www").replace("wws", "www")
    return {
        "idle": from_grid(head + _BODY, colors),
        "blink": from_grid(blink + _BODY, colors),
        "ouch": from_grid(ouch + _BODY, colors),
        "happy": from_grid(happy + _BODY, colors),
    }


class Diver:
    """One student. (x, floor_y) is where the feet touch the floor, centred."""

    WIDTH, HEIGHT = 32, 42

    def __init__(self, who: str, x: int, floor_y: int) -> None:
        if who == "alice":
            self.frames = _diver_frames(_ALICE_HEAD, _ALICE_COLORS)
            self.accent: Color = PINK
        else:
            self.frames = _diver_frames(_BOB_HEAD, _BOB_COLORS)
            self.accent = SKY
        self.who = who
        self.x = x
        self.floor_y = floor_y
        self.time = random.uniform(0.0, 10.0)
        self.blink_in = random.uniform(1.0, 4.0)
        self.hop_time = 0.0      # > 0 while doing a happy hop
        self.ouch_time = 0.0     # > 0 while flinching

    def cheer(self) -> None:
        self.hop_time = 0.45
        self.ouch_time = 0.0

    def flinch(self) -> None:
        self.ouch_time = 0.45
        self.hop_time = 0.0

    def update(self, dt: float) -> None:
        self.time += dt
        self.blink_in -= dt
        if self.blink_in < -0.12:
            self.blink_in = random.uniform(1.5, 4.5)
        self.hop_time = max(0.0, self.hop_time - dt)
        self.ouch_time = max(0.0, self.ouch_time - dt)

    @property
    def top(self) -> int:
        """Screen y of the top of the helmet (without hop offset)."""
        return self.floor_y - self.HEIGHT

    def draw(self, target: pygame.Surface) -> None:
        dx = dy = 0
        if self.ouch_time > 0:
            frame = self.frames["ouch"]
            dx = int(math.sin(self.ouch_time * 60.0) * 2)
        elif self.hop_time > 0:
            frame = self.frames["happy"]
            dy = -int(math.sin((0.45 - self.hop_time) / 0.45 * math.pi) * 7)
        else:
            frame = self.frames["blink" if self.blink_in < 0 else "idle"]
            dy = -int(math.sin(self.time * 2.2) * 1.2 + 0.5)   # gentle breathing bob
        target.blit(frame, (self.x - self.WIDTH // 2 + dx, self.floor_y - self.HEIGHT + dy))


# ----------------------------------------------------------------------------
# Cards: the question the teacher hands over, and the answer held up in reply.
# ----------------------------------------------------------------------------
CARD_W, CARD_H = 16, 20
_card_cache: dict[tuple, pygame.Surface] = {}


def card(digit: int | str, face: Color, edge: Color, ink: Color = INK) -> pygame.Surface:
    """A small card with one big digit on it."""
    key = (digit, face, edge, ink)
    surf = _card_cache.get(key)
    if surf is None:
        surf = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
        pygame.draw.rect(surf, INK, (0, 0, CARD_W, CARD_H), border_radius=3)
        pygame.draw.rect(surf, edge, (1, 1, CARD_W - 2, CARD_H - 2), border_radius=2)
        pygame.draw.rect(surf, face, (2, 2, CARD_W - 4, CARD_H - 5), border_radius=1)
        pixelfont.draw(surf, str(digit), (CARD_W // 2, 3), ink, scale=2, align="center")
        _card_cache[key] = surf
    return surf


def question_card(bit: int) -> pygame.Surface:
    return card(bit, YELLOW, ORANGE)


def answer_card(bit: int, accent: Color) -> pygame.Surface:
    return card(bit, WHITE, accent)
