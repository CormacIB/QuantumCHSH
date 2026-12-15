"""Results: the best classical exam next to the best quantum exam."""
from __future__ import annotations

from typing import Callable

import pygame

from . import pixelfont
from .app import App, ExamRecord, Scene
from .palette import CYAN, DEEP, INK, MAGENTA, SILVER, SKY, SLATE, STEEL, WHITE, YELLOW, Color
from .quantum import QUANTUM_BEST
from .rules import CLASSICAL_BOUND, s_standard_error, s_value
from .ui import ADVANCE_KEYS, Button, panel

_BOARD = (30, 22, 60)
_X0, _WIDTH = 150, 260          # the bars run from a 50% pass rate to 100%


def _to_x(rate: float) -> int:
    return _X0 + int(round((max(0.5, min(1.0, rate)) - 0.5) / 0.5 * _WIDTH))


class ResultsScene(Scene):
    def __init__(self, app: App, on_lab: Callable[[], None], on_huddle: Callable[[], None],
                 on_title: Callable[[], None]) -> None:
        super().__init__(app)
        self.classical = app.progress.best("classical")
        self.quantum = app.progress.best("quantum")
        self.buttons = (
            (Button((40, 244, 124, 18), "QUANTUM LAB", keys=ADVANCE_KEYS, color=(96, 60, 160)), on_lab),
            (Button((178, 244, 124, 18), "CLASSICAL HUDDLE", keys=(pygame.K_c,)), on_huddle),
            (Button((316, 244, 124, 18), "TITLE SCREEN", keys=(pygame.K_t,)), on_title),
        )

    def handle_event(self, event: pygame.event.Event) -> None:
        for button, action in self.buttons:
            if button.handle(event):
                action()
                return

    def _draw_row(self, target, y: int, title: str, record: ExamRecord | None, color: Color) -> None:
        pixelfont.draw(target, title, (20, y), color)
        pygame.draw.rect(target, INK, (_X0 - 1, y - 1, _WIDTH + 2, 14))
        target.fill(STEEL, (_X0, y, _WIDTH, 12))
        if record is None:
            pixelfont.draw(target, "no exam yet", (20, y + 11), SLATE)
            return
        pixelfont.draw(target, record.plan, (20, y + 14), SILVER)
        target.fill(color, (_X0, y, _to_x(record.win_rate) - _X0, 12))
        pixelfont.draw(target, f"{record.win_rate:.1%}", (_X0 + _WIDTH + 6, y + 2), WHITE)

    def _stat_line(self, record: ExamRecord | None, name: str, theory: str) -> str:
        if record is None:
            return f"{name}  no exam yet"
        s = s_value(record.win_rate)
        return (f"{name}  S = {s:.2f} ±{s_standard_error(record.wins, record.rounds):.2f}   "
                f"over {record.rounds} rounds      theory: {theory}")

    def draw(self, target: pygame.Surface) -> None:
        target.fill(INK)
        panel(target, (2, 2, 476, 266), _BOARD, CYAN)
        pixelfont.draw(target, "BELL'S INEQUALITY: BROKEN", (240, 8), CYAN, 2, align="center", shadow=INK)

        panel(target, (12, 32, 456, 104), DEEP, SLATE)
        x75, x80, x85 = _to_x(0.75), _to_x(0.80), _to_x(QUANTUM_BEST)
        pixelfont.draw(target, "classical limit 75%", (x75 - 4, 39), WHITE, align="right")
        pixelfont.draw(target, "quantum limit 85.4%", (x85 + 4, 39), MAGENTA)
        self._draw_row(target, 54, "BEST CLASSICAL EXAM", self.classical, SKY)
        self._draw_row(target, 86, "BEST QUANTUM EXAM", self.quantum, MAGENTA)
        target.fill(WHITE, (x75, 50, 1, 60))
        target.fill(MAGENTA, (x85, 50, 1, 60))
        for y in range(50, 110, 3):
            target.set_at((x80, y), YELLOW)
        pixelfont.draw(target, "50%", (_X0, 115), SILVER)
        pixelfont.draw(target, "100%", (_X0 + _WIDTH, 115), SILVER, align="right")
        pixelfont.draw(target, "pass mark 80%", (x80, 122), YELLOW, align="center")

        panel(target, (12, 140, 456, 48), DEEP, SLATE)
        pixelfont.draw(target, self._stat_line(self.classical, "Classical:", "|S| ≤ 2"), (20, 146), SKY)
        pixelfont.draw(target, self._stat_line(self.quantum, "Quantum:  ", "|S| ≤ 2√2 ≈ 2.83"), (20, 158), MAGENTA)
        if self.quantum is not None:
            s = s_value(self.quantum.win_rate)
            sigmas = (s - CLASSICAL_BOUND) / s_standard_error(self.quantum.wins, self.quantum.rounds)
            if sigmas > 0:
                note = f"That quantum exam sits {sigmas:.1f} standard errors above the classical limit of 2."
            else:
                note = "That quantum exam did not get above the classical limit of 2."
            pixelfont.draw(target, note, (20, 172), WHITE)

        takeaway = ("Same exam, same wall, no messages. Fixed classical plans pass at most 3 question pairs "
                    "in 4. Measuring an entangled pair at the right angles passes about 85% on every pair, "
                    "which no plan agreed in advance can copy.")
        for i, line in enumerate(pixelfont.wrap(takeaway, 440)):
            pixelfont.draw(target, line, (240, 195 + i * 11), WHITE, align="center")
        for button, _action in self.buttons:
            button.draw(target, self.app.mouse)
