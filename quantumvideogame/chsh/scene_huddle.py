"""The huddle: Alice and Bob agree on a classical plan before the exam."""
from __future__ import annotations

from typing import Callable

import pygame

from . import pixelfont
from .app import App, Scene
from .battle import BOSS_HP, TEAM_HP
from .palette import (
    DEEP, INK, LIME, ORANGE, PINK, SAND_DARK, SILVER, SKY, SLATE, STEEL, WHITE, YELLOW,
)
from .rules import (
    PLAYER_RULE_NAMES, PLAYER_RULES, QUESTION_PAIRS, ClassicalStrategy, answers_must_match,
    average_win_probability, round_won, rule_symbol,
)
from .sprites import Diver
from .ui import ADVANCE_KEYS, Button, panel

_BOARD = (22, 44, 52)
_GOOD_FILL, _BAD_FILL = (28, 88, 70), (96, 38, 56)


class HuddleScene(Scene):
    def __init__(self, app: App, on_exam: Callable[[ClassicalStrategy], None],
                 on_quantum: Callable[[], None] | None = None) -> None:
        super().__init__(app)
        self.on_exam = on_exam
        self.on_quantum = on_quantum      # None until the Quantum Lab has been unlocked
        alice_rule, bob_rule = app.progress.last_plan
        self.alice_rule = list(alice_rule)      # alice_rule[x] is Alice's answer to x
        self.bob_rule = list(bob_rule)
        self.alice = Diver("alice", 36, 98)
        self.bob = Diver("bob", 350, 98)

        # Answer toggles: (who, question, answer) -> button.
        self.toggles: dict[tuple[str, int, int], Button] = {}
        for who, x0 in (("alice", 100), ("bob", 414)):
            for question in (0, 1):
                for answer in (0, 1):
                    rect = (x0 + answer * 24, 101 + question * 18, 22, 14)
                    self.toggles[(who, question, answer)] = Button(rect, str(answer))
        self.toggle_keys = {pygame.K_1: ("alice", 0), pygame.K_2: ("alice", 1),
                            pygame.K_3: ("bob", 0), pygame.K_4: ("bob", 1)}

        # The 4x4 map of every plan: rows are Alice's rule, columns are Bob's.
        self.cells: dict[tuple[int, int], pygame.Rect] = {
            (r, c): pygame.Rect(62 + c * 42, 183 + r * 14, 40, 12) for r in range(4) for c in range(4)
        }
        if on_quantum is None:
            self.start = Button((292, 232, 124, 24), "START EXAM", keys=ADVANCE_KEYS, color=(40, 120, 84))
        else:
            self.start = Button((248, 232, 104, 24), "START EXAM", keys=ADVANCE_KEYS, color=(40, 120, 84))
        self.quantum = Button((358, 232, 104, 24), "QUANTUM LAB", keys=(pygame.K_q,), color=(96, 60, 160))
        self._remember()

    # -- state ----------------------------------------------------------------
    @property
    def strategy(self) -> ClassicalStrategy:
        return ClassicalStrategy(tuple(self.alice_rule), tuple(self.bob_rule))

    def _remember(self) -> None:
        plan = (tuple(self.alice_rule), tuple(self.bob_rule))
        self.app.progress.last_plan = plan
        self.app.progress.plans_seen.add(plan)

    def _set(self, who: str, question: int, answer: int) -> None:
        (self.alice_rule if who == "alice" else self.bob_rule)[question] = answer
        self._remember()

    # -- events ---------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> None:
        for (who, question, answer), button in self.toggles.items():
            if button.handle(event):
                self._set(who, question, answer)
        if event.type == pygame.KEYDOWN and event.key in self.toggle_keys:
            who, question = self.toggle_keys[event.key]
            rule = self.alice_rule if who == "alice" else self.bob_rule
            self._set(who, question, 1 - rule[question])
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for (r, c), rect in self.cells.items():
                if rect.collidepoint(event.pos):
                    self.alice_rule = list(PLAYER_RULES[r])
                    self.bob_rule = list(PLAYER_RULES[c])
                    self._remember()
        if self.on_quantum is not None and self.quantum.handle(event):
            self.on_quantum()
        elif self.start.handle(event):
            self.on_exam(self.strategy)

    def update(self, dt: float) -> None:
        self.alice.update(dt)
        self.bob.update(dt)

    # -- drawing --------------------------------------------------------------
    def _draw_player_card(self, target, who: str, x: int) -> None:
        is_alice = who == "alice"
        diver = self.alice if is_alice else self.bob
        rule = tuple(self.alice_rule if is_alice else self.bob_rule)
        q, ans = ("x", "a") if is_alice else ("y", "b")
        panel(target, (x, 44, 142, 104), DEEP, diver.accent)
        diver.draw(target)
        pixelfont.draw(target, "ALICE" if is_alice else "BOB", (x + 50, 52), diver.accent)
        pixelfont.draw(target, f"sees only {q}", (x + 50, 64), SILVER)
        pixelfont.draw(target, f"answers with {ans}", (x + 50, 75), SILVER)
        for question in (0, 1):
            y = 104 + question * 18
            pixelfont.draw(target, f"If {q} = {question},  {ans} =", (x + 8, y), WHITE)
            for answer in (0, 1):
                button = self.toggles[(who, question, answer)]
                button.selected = rule[question] == answer
                button.draw(target, self.app.mouse)
        pixelfont.draw(target, PLAYER_RULE_NAMES[rule], (x + 71, 137), diver.accent, align="center")

    def _draw_table(self, target, strategy: ClassicalStrategy) -> None:
        panel(target, (160, 44, 160, 104), DEEP, SLATE)
        for label, x in (("x", 172), ("y", 186), ("must", 202), ("a", 250), ("b", 264)):
            pixelfont.draw(target, label, (x, 50), SILVER)
        passes = 0
        for row, (x, y) in enumerate(QUESTION_PAIRS):
            ry = 63 + row * 13
            a, b = strategy.answer(x, y)
            won = round_won(x, y, a, b)
            passes += won
            if row % 2 == 0:
                target.fill((24, 30, 54), (164, ry - 2, 152, 12))
            match = answers_must_match(x, y)
            pixelfont.draw(target, str(x), (172, ry), WHITE)
            pixelfont.draw(target, str(y), (186, ry), WHITE)
            pixelfont.draw(target, "match" if match else "differ", (202, ry), WHITE if match else ORANGE)
            pixelfont.draw(target, str(a), (250, ry), PINK)
            pixelfont.draw(target, str(b), (264, ry), SKY)
            pixelfont.draw(target, "✓ pass" if won else "✗ fail", (282, ry), LIME if won else ORANGE)
        color = LIME if passes == 3 else ORANGE
        pixelfont.draw(target, f"passes {passes} of the 4 pairs", (240, 119), WHITE, align="center")
        pixelfont.draw(target, f"AVERAGE {passes * 25}%", (240, 132), color, align="center")

    def _draw_map(self, target) -> None:
        progress = self.app.progress
        panel(target, (12, 154, 222, 108), DEEP, SLATE)
        pixelfont.draw(target, "ALL 16 CLASSICAL PLANS", (20, 160), YELLOW)
        current = (tuple(self.alice_rule), tuple(self.bob_rule))
        for c, rule in enumerate(PLAYER_RULES):
            pixelfont.draw(target, rule_symbol(rule, "b", "y"), (82 + c * 42, 172), SKY, align="center")
        for r, rule in enumerate(PLAYER_RULES):
            pixelfont.draw(target, rule_symbol(rule, "a", "x"), (20, 185 + r * 14), PINK)
        for (r, c), rect in self.cells.items():
            plan = (PLAYER_RULES[r], PLAYER_RULES[c])
            known = progress.seen_classical_wall or plan in progress.plans_seen
            passes = round(average_win_probability(ClassicalStrategy(*plan)) * 4)
            if known:
                fill, text, label = (_GOOD_FILL, LIME, "3/4") if passes == 3 else (_BAD_FILL, PINK, "1/4")
            else:
                fill, text, label = STEEL, SLATE, "?"
            pygame.draw.rect(target, YELLOW if plan == current else INK, rect.inflate(2, 2), border_radius=2)
            target.fill(fill, rect)
            pixelfont.draw(target, label, (rect.centerx, rect.y + 2), text, align="center")
        seen = 16 if progress.seen_classical_wall else len(progress.plans_seen)
        pixelfont.draw(target, f"seen {seen}/16", (226, 160), SILVER, align="right")
        pixelfont.draw(target, "Click a square to load that plan.", (20, 245), SILVER)

    def draw(self, target: pygame.Surface) -> None:
        target.fill(INK)
        panel(target, (2, 2, 476, 266), _BOARD, SAND_DARK)
        pixelfont.draw(target, "THE HUDDLE", (240, 8), YELLOW, 2, align="center", shadow=INK)
        pixelfont.draw(target, "Agree on a plan now. Once the exam starts there is no talking.",
                       (240, 30), WHITE, align="center")
        strategy = self.strategy
        self._draw_player_card(target, "alice", 12)
        self._draw_player_card(target, "bob", 326)
        self._draw_table(target, strategy)
        self._draw_map(target)

        panel(target, (240, 154, 228, 108), DEEP, SLATE)
        text = (f"Each pass costs Prof. Ink 1 HP (he has {BOSS_HP}). Each fail costs your team 1 HP "
                f"(you have {TEAM_HP}). To win you must pass more than 80% of the rounds.")
        for i, line in enumerate(pixelfont.wrap(text, 210)):
            pixelfont.draw(target, line, (248, 161 + i * 10), WHITE)
        average = average_win_probability(strategy)
        pixelfont.draw(target, f"This plan averages {average:.0%}.", (354, 214),
                       LIME if average >= 0.75 else ORANGE, align="center")
        self.start.draw(target, self.app.mouse)
        if self.on_quantum is not None:
            self.quantum.draw(target, self.app.mouse)
