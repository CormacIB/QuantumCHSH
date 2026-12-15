"""Dialogue scenes: the characters talk in front of the classroom."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import pygame

from . import pixelfont
from .app import App, Scene
from .palette import DEEP, INK, LIME, OCTO_LIGHT, ORANGE, PINK, SILVER, SKY, WHITE, YELLOW, Color
from .ui import ADVANCE_KEYS, DialogueBox, panel
from .world import Classroom, Octopus


@dataclass(frozen=True)
class Line:
    speaker: str            # "ink", "alice" or "bob"
    text: str
    show: str = ""          # "rule" pins the rule card to the screen for this line
    mood: str = "calm"      # Professor Ink's expression while this line is up


_NAMES: dict[str, tuple[str, Color]] = {
    "ink": ("PROF. INK", OCTO_LIGHT),
    "alice": ("ALICE", PINK),
    "bob": ("BOB", SKY),
}


def _portraits(room: Classroom) -> dict[str, pygame.Surface]:
    """Head shots for the dialogue box, cut from the same art used in the room."""
    canvas = pygame.Surface((80, 80), pygame.SRCALPHA)
    octo = Octopus((40, 44))
    octo.blink_in = 1.0
    octo.draw(canvas)
    return {
        "ink": canvas.subsurface((8, 8, 64, 64)).copy(),
        "alice": pygame.transform.scale(room.alice.frames["idle"].subsurface((0, 0, 32, 26)), (48, 39)),
        "bob": pygame.transform.scale(room.bob.frames["idle"].subsurface((0, 0, 32, 26)), (48, 39)),
    }


def draw_rule_card(target: pygame.Surface, pos: tuple[int, int]) -> None:
    """The win rule as a table: which answers pass for each pair of questions."""
    x, y = pos
    panel(target, (x, y, 138, 76), DEEP, YELLOW)
    pixelfont.draw(target, "PASS IF  x∧y = a⊕b", (x + 69, y + 6), YELLOW, align="center")
    pixelfont.draw(target, "x", (x + 14, y + 19), SILVER)
    pixelfont.draw(target, "y", (x + 30, y + 19), SILVER)
    pixelfont.draw(target, "answers must", (x + 48, y + 19), SILVER)
    for row, (qx, qy) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        ry = y + 31 + row * 11
        differ = qx & qy
        color = ORANGE if differ else WHITE
        pixelfont.draw(target, str(qx), (x + 14, ry), color)
        pixelfont.draw(target, str(qy), (x + 30, ry), color)
        pixelfont.draw(target, "DIFFER  (a ≠ b)" if differ else "MATCH  (a = b)", (x + 48, ry), color if differ else LIME)


class StoryScene(Scene):
    def __init__(self, app: App, lines: list[Line], on_done: Callable[[], None], realm: str = "classical") -> None:
        super().__init__(app)
        self.lines = lines
        self.on_done = on_done
        self.room = Classroom(realm)
        self.box = DialogueBox()
        self.portraits = _portraits(self.room)
        self.index = -1
        self._advance()

    def _advance(self) -> None:
        self.index += 1
        if self.index >= len(self.lines):
            self.on_done()
            return
        line = self.lines[self.index]
        name, color = _NAMES[line.speaker]
        self.box.say(name, line.text, color, self.portraits[line.speaker])
        octo = self.room.octopus
        octo.mood = line.mood
        octo.look = {"ink": 0.0, "alice": -1.0, "bob": 1.0}[line.speaker]
        if line.speaker == "alice":
            self.room.alice.cheer()
        elif line.speaker == "bob":
            self.room.bob.cheer()

    def handle_event(self, event: pygame.event.Event) -> None:
        pressed = (event.type == pygame.KEYDOWN and event.key in ADVANCE_KEYS) or (
            event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
        )
        if not pressed or self.index >= len(self.lines):
            return
        if self.box.finished:
            self._advance()
        else:
            self.box.finish()

    def update(self, dt: float) -> None:
        self.room.update(dt)
        self.box.update(dt)

    def draw(self, target: pygame.Surface) -> None:
        self.room.draw_back(target)
        self.room.draw_front(target)
        line = self.lines[min(self.index, len(self.lines) - 1)]
        if line.show == "rule":
            draw_rule_card(target, (8, 8))
        self.box.draw(target)
        pixelfont.draw(target, f"{min(self.index + 1, len(self.lines))}/{len(self.lines)}", (472, 8), INK, align="right")
