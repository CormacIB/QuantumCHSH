"""The Quantum Lab: choose the four measuring angles for the entangled pair."""
from __future__ import annotations

import math
from typing import Callable

import pygame

from . import pixelfont
from .app import App, Scene
from .palette import (
    CYAN, DEEP, INK, LIME, MAGENTA, ORANGE, PINK, SILVER, SKY, SLATE, STEEL, WHITE, YELLOW, Color,
)
from .quantum import QuantumStrategy, angle_gap, format_angle, wrap_angle
from .rules import QUESTION_PAIRS, answers_must_match, average_win_probability, s_value
from .ui import ADVANCE_KEYS, Button, panel

STEP = 7.5                      # degrees per click, key press or drag notch
_BOARD = (30, 22, 60)
_FACE = (44, 32, 84)

_EXPLAIN = (
    "Same angle: the two answers always match.",
    "A gap apart: they match with chance cos²(gap).",
    "Alone, each answer is a 50/50 coin flip, whatever the other dial does.",
)
_HINTS = (
    "With every dial at 0° the answers always match. That passes three question pairs and "
    "always fails x = 1, y = 1: 75%, no better than a classical plan.",
    "A gap of 22.5° still matches about 85% of the time. A gap of 67.5° matches only about "
    "15% of the time, so it DIFFERS about 85% of the time.",
    "Set Alice to 0° and 45°. Put Bob's y = 0 dial halfway between them. Put Bob's y = 1 dial "
    "the same distance from 0°, on the other side.",
)


class Dial:
    """A round dial. The bright bar is the measuring direction (the 'answer 0' axis)."""

    def __init__(self, center: tuple[int, int], radius: int, color: Color) -> None:
        self.center = center
        self.radius = radius
        self.color = color
        self.angle = 0.0
        self.selected = False
        self._dragging = False

    def contains(self, pos: tuple[int, int]) -> bool:
        return math.hypot(pos[0] - self.center[0], pos[1] - self.center[1]) <= self.radius + 3

    def turn(self, steps: int) -> None:
        self.angle = wrap_angle(self.angle + steps * STEP)

    def _point_at(self, pos: tuple[int, int]) -> None:
        dx, dy = pos[0] - self.center[0], self.center[1] - pos[1]     # screen y runs downward
        if dx or dy:
            raw = math.degrees(math.atan2(dy, dx))
            self.angle = wrap_angle(round(raw / STEP) * STEP)

    def handle(self, event: pygame.event.Event) -> bool:
        """Return True when the click or drag landed on this dial."""
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.contains(event.pos):
            self._dragging = True
            self._point_at(event.pos)
            return True
        if event.type == pygame.MOUSEMOTION and self._dragging:
            self._point_at(event.pos)
            return True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._dragging = False
        return False

    def draw(self, target: pygame.Surface) -> None:
        cx, cy = self.center
        r = self.radius
        if self.selected:
            pygame.draw.circle(target, YELLOW, (cx, cy), r + 4, 1)
        pygame.draw.circle(target, INK, (cx, cy), r + 2)
        pygame.draw.circle(target, _FACE, (cx, cy), r)
        pygame.draw.circle(target, self.color, (cx, cy), r, 1)
        for k in range(16):      # a tick every 22.5 degrees
            a = math.radians(k * 22.5)
            target.set_at((int(round(cx + math.cos(a) * (r - 3))), int(round(cy - math.sin(a) * (r - 3)))), SLATE)
        target.fill(STEEL, (cx - r + 5, cy, 2 * r - 9, 1))            # the 0 degree reference
        t = math.radians(self.angle)
        ux, uy = math.cos(t), -math.sin(t)
        reach = r - 5
        pygame.draw.line(target, SLATE, (cx - uy * reach, cy + ux * reach), (cx + uy * reach, cy - ux * reach))
        pygame.draw.line(target, WHITE, (cx - ux * reach, cy - uy * reach), (cx + ux * reach, cy + uy * reach), 2)
        pygame.draw.circle(target, self.color, (cx, cy), 3)
        target.set_at((cx - 1, cy - 1), WHITE)


class LabScene(Scene):
    def __init__(self, app: App, on_exam: Callable[[QuantumStrategy], None], on_huddle: Callable[[], None]) -> None:
        super().__init__(app)
        self.on_exam = on_exam
        self.on_huddle = on_huddle
        alice, bob = app.progress.quantum_angles
        # Dial order: Alice x=0, Alice x=1, Bob y=0, Bob y=1.
        self.dials = [Dial((50, 102), 22, PINK), Dial((116, 102), 22, PINK),
                      Dial((364, 102), 22, SKY), Dial((430, 102), 22, SKY)]
        for dial, angle in zip(self.dials, (*alice, *bob)):
            dial.angle = wrap_angle(angle)
        self.selected = 0
        self.hint = 0                                   # 0 = explanation, 1..3 = that hint
        self.steppers: list[tuple[Button, int, int]] = []
        for i, dial in enumerate(self.dials):
            cx = dial.center[0]
            self.steppers.append((Button((cx - 32, 128, 13, 12), "-"), i, -1))
            self.steppers.append((Button((cx + 19, 128, 13, 12), "+"), i, +1))
        self.start = Button((324, 167, 136, 22), "START EXAM", keys=ADVANCE_KEYS, color=(40, 120, 84))
        self.rates = Button((324, 194, 136, 15), "", keys=(pygame.K_p,))
        self.hint_button = Button((324, 213, 66, 15), "HINT", keys=(pygame.K_h,))
        self.reset = Button((394, 213, 66, 15), "RESET", keys=(pygame.K_r,))
        self.huddle = Button((324, 232, 136, 15), "CLASSICAL HUDDLE", keys=(pygame.K_c,))

    # -- state ----------------------------------------------------------------
    @property
    def strategy(self) -> QuantumStrategy:
        a0, a1, b0, b1 = (d.angle for d in self.dials)
        return QuantumStrategy((a0, a1), (b0, b1))

    def _remember(self) -> None:
        s = self.strategy
        self.app.progress.quantum_angles = (s.alice, s.bob)

    # -- events ---------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> None:
        progress = self.app.progress
        for i, dial in enumerate(self.dials):
            if dial.handle(event):
                self.selected = i
                self._remember()
        for button, i, direction in self.steppers:
            if button.handle(event):
                self.selected = i
                self.dials[i].turn(direction)
                self._remember()
        if event.type == pygame.MOUSEWHEEL:
            for i, dial in enumerate(self.dials):
                if dial.contains(self.app.mouse):
                    self.selected = i
                    dial.turn(1 if event.y > 0 else -1)
                    self._remember()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_TAB:
                self.selected = (self.selected + 1) % len(self.dials)
            elif pygame.K_1 <= event.key <= pygame.K_4:
                self.selected = event.key - pygame.K_1
            elif event.key in (pygame.K_LEFT, pygame.K_UP):
                self.dials[self.selected].turn(+1)
                self._remember()
            elif event.key in (pygame.K_RIGHT, pygame.K_DOWN):
                self.dials[self.selected].turn(-1)
                self._remember()
        if self.rates.handle(event):
            progress.show_pass_rates = not progress.show_pass_rates
        if self.hint_button.handle(event):
            self.hint = (self.hint + 1) % (len(_HINTS) + 1)
        if self.reset.handle(event):
            for dial in self.dials:
                dial.angle = 0.0
            self._remember()
        if self.huddle.handle(event):
            self.on_huddle()
        elif self.start.handle(event):
            self._remember()
            self.on_exam(self.strategy)

    # -- drawing --------------------------------------------------------------
    def _draw_player_card(self, target, x: int, name: str, color: Color, q: str, dials: list[Dial]) -> None:
        panel(target, (x, 44, 142, 112), DEEP, color)
        pixelfont.draw(target, name, (x + 8, 50), color)
        pixelfont.draw(target, "measures at", (x + 12 + pixelfont.text_width(name), 50), SILVER)
        for question, dial in enumerate(dials):
            cx = dial.center[0]
            pixelfont.draw(target, f"if {q} = {question}", (cx, 66), WHITE, align="center")
            dial.selected = self.dials[self.selected] is dial
            dial.draw(target)
            pixelfont.draw(target, format_angle(dial.angle), (cx, 130), WHITE, align="center")
        pixelfont.draw(target, "drag or scroll to turn", (x + 71, 145), SLATE, align="center")

    def _draw_table(self, target, strategy: QuantumStrategy, show: bool) -> None:
        panel(target, (160, 44, 160, 112), DEEP, SLATE)
        for label, x, align in (("x", 170, "left"), ("y", 182, "left"), ("must", 196, "left"),
                                ("gap", 262, "right"), ("pass", 312, "right")):
            pixelfont.draw(target, label, (x, 50), SILVER, align=align)
        for row, (x, y) in enumerate(QUESTION_PAIRS):
            ry = 63 + row * 13
            if row % 2 == 0:
                target.fill((24, 30, 54), (164, ry - 2, 152, 12))
            match = answers_must_match(x, y)
            pixelfont.draw(target, str(x), (170, ry), WHITE)
            pixelfont.draw(target, str(y), (182, ry), WHITE)
            pixelfont.draw(target, "match" if match else "differ", (196, ry), WHITE if match else ORANGE)
            pixelfont.draw(target, format_angle(angle_gap(strategy.alice[x], strategy.bob[y])), (262, ry), CYAN, align="right")
            if show:
                chance = strategy.win_probability(x, y)
                color = LIME if chance >= 0.8 else (YELLOW if chance >= 0.5 else ORANGE)
                pixelfont.draw(target, f"{chance:.1%}", (312, ry), color, align="right")
            else:
                pixelfont.draw(target, "?", (312, ry), SLATE, align="right")
        if not show:
            pixelfont.draw(target, "AVERAGE  ?", (240, 119), SILVER, align="center")
            pixelfont.draw(target, "run an exam to find out", (240, 132), SLATE, align="center")
            return
        average = average_win_probability(strategy)
        if average > 0.8:
            color, note = LIME, "beats the 80% pass mark"
        elif average > 0.75 + 1e-9:
            color, note = YELLOW, "above classical, below 80%"
        elif average > 0.75 - 1e-9:
            color, note = SILVER, "same as the best classical"
        else:
            color, note = ORANGE, "worse than classical"
        pixelfont.draw(target, f"AVERAGE {average:.1%}   S = {s_value(average):.2f}", (240, 119), color, align="center")
        pixelfont.draw(target, note, (240, 132), color, align="center")

    def _draw_curve(self, target, strategy: QuantumStrategy, show: bool) -> None:
        """Match chance against the gap between the two dials: the cos² rule as a picture."""
        x0, x1, y0, y1 = 196, 296, 180, 236
        target.fill(WHITE, (198, 168, 5, 5))
        target.fill(DEEP, (199, 169, 3, 3))
        pixelfont.draw(target, "match", (206, 166), WHITE)
        target.fill(ORANGE, (246, 168, 5, 5))
        pixelfont.draw(target, "differ", (254, 166), ORANGE)
        target.fill(SLATE, (x0, y0, 1, y1 - y0 + 1))
        target.fill(SLATE, (x0, y1, x1 - x0 + 1, 1))
        previous = None
        for px in range(x1 - x0 + 1):
            gap = px / (x1 - x0) * 90.0
            point = (x0 + px, int(round(y1 - math.cos(math.radians(gap)) ** 2 * (y1 - y0))))
            if previous is not None:
                pygame.draw.line(target, CYAN, previous, point)
            previous = point
        pixelfont.draw(target, "100%", (x0 - 3, y0 - 3), SILVER, align="right")
        pixelfont.draw(target, "0%", (x0 - 3, y1 - 6), SILVER, align="right")
        for label, gap in (("0°", 0), ("45°", 45), ("90°", 90)):
            pixelfont.draw(target, label, (x0 + int(gap / 90 * (x1 - x0)), y1 + 3), SILVER, align="center")
        pixelfont.draw(target, "chance to match, by gap", (x0 + (x1 - x0) // 2, y1 + 14), SLATE, align="center")
        if not show:
            return
        for x, y in QUESTION_PAIRS:      # one marker per question pair, sitting on the curve
            gap = angle_gap(strategy.alice[x], strategy.bob[y])
            px = x0 + int(round(gap / 90.0 * (x1 - x0)))
            py = int(round(y1 - math.cos(math.radians(gap)) ** 2 * (y1 - y0)))
            if answers_must_match(x, y):
                pygame.draw.rect(target, WHITE, (px - 3, py - 3, 7, 7), 1)
            else:
                target.fill(ORANGE, (px - 2, py - 2, 5, 5))

    def draw(self, target: pygame.Surface) -> None:
        progress = self.app.progress
        show = progress.show_pass_rates
        strategy = self.strategy
        target.fill(INK)
        panel(target, (2, 2, 476, 266), _BOARD, MAGENTA)
        pixelfont.draw(target, "THE QUANTUM LAB", (240, 8), CYAN, 2, align="center", shadow=INK)
        pixelfont.draw(target, "You share an entangled pair. Each question picks the angle its student measures at.",
                       (240, 30), WHITE, align="center")
        self._draw_player_card(target, 12, "ALICE", PINK, "x", self.dials[:2])
        self._draw_player_card(target, 326, "BOB", SKY, "y", self.dials[2:])
        for button, _i, _direction in self.steppers:
            button.draw(target, self.app.mouse)
        self._draw_table(target, strategy, show)

        panel(target, (12, 160, 300, 102), DEEP, SLATE)
        if self.hint:
            pixelfont.draw(target, f"HINT {self.hint} OF {len(_HINTS)}", (20, 166), YELLOW)
            paragraphs = (_HINTS[self.hint - 1],)
        else:
            pixelfont.draw(target, "THE PAIR: (|00> + |11>)/√2", (20, 166), CYAN)
            paragraphs = _EXPLAIN
        y = 180
        for paragraph in paragraphs:
            for line in pixelfont.wrap(paragraph, 148):
                pixelfont.draw(target, line, (20, y), WHITE)
                y += 10
            y += 3
        self._draw_curve(target, strategy, show)

        panel(target, (316, 160, 152, 102), DEEP, SLATE)
        self.rates.label = "PASS RATES: ON" if show else "PASS RATES: OFF"
        self.hint_button.selected = self.hint > 0
        for button in (self.start, self.rates, self.hint_button, self.reset, self.huddle):
            button.draw(target, self.app.mouse)
        best = progress.best("quantum")
        if best is not None:
            pixelfont.draw(target, f"best quantum exam: {best.win_rate:.1%}", (392, 250), SILVER, align="center")
