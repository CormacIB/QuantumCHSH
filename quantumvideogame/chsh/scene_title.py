"""Title screen."""
from __future__ import annotations

import math
from typing import Callable

import pygame

from . import pixelfont
from .app import App, Scene
from .palette import INK, PLUM, SAND_DEEP, WHITE, YELLOW, mix
from .ui import ADVANCE_KEYS
from .world import CANVAS_W, Classroom

GAME_NAME = "SPOOKY EXAM"
TAGLINE = "a CHSH game: can you beat Bell's inequality?"


class TitleScene(Scene):
    handles_escape = True

    def __init__(self, app: App, on_start: Callable[[], None]) -> None:
        super().__init__(app)
        self.on_start = on_start
        self.room = Classroom()
        self.room.octopus.mood = "smug"
        self.time = 0.0

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.app.running = False
        elif (event.type == pygame.KEYDOWN and event.key in ADVANCE_KEYS) or (
            event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
        ):
            self.on_start()

    def update(self, dt: float) -> None:
        self.time += dt
        self.room.octopus.look = math.sin(self.time * 0.8)
        self.room.update(dt)

    def draw(self, target: pygame.Surface) -> None:
        self.room.draw_back(target)
        self.room.draw_front(target)
        # Each title letter bobs on its own little wave.
        scale = 3
        x = CANVAS_W // 2 - pixelfont.text_width(GAME_NAME, scale) // 2
        for i, ch in enumerate(GAME_NAME):
            y = 7 + int(round(math.sin(self.time * 2.4 + i * 0.55) * 2))
            pixelfont.draw(target, ch, (x, y), YELLOW, scale, shadow=PLUM)
            x += pixelfont.text_width(ch, scale) + scale if ch != " " else 4 * scale
        pixelfont.draw(target, TAGLINE, (CANVAS_W // 2, 34), WHITE, align="center", shadow=INK)
        if int(self.time * 1.6) % 2 == 0:
            pixelfont.draw(target, "PRESS SPACE TO START", (CANVAS_W // 2, 224), WHITE, 2, align="center", shadow=INK)
        pixelfont.draw(target, "F11 fullscreen      ESC quit", (CANVAS_W // 2, 252), mix(SAND_DEEP, INK, 0.45), align="center")
