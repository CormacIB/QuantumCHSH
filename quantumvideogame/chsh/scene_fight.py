"""The exam, played out as a boss fight against Professor Ink.

One round, as a fraction u of its running time:
    0.00  arms reach out carrying the question cards (x to Alice, y to Bob)
    0.19  cards drop into the domes, arms pull back
    0.26  (quantum only) each student's measuring ring swings to the angle their question picked
    0.46  each student holds up an answer card (a, b); in quantum mode this is the measurement
    0.56  the answers float up to the professor
    0.70  verdict: x AND y compared with a XOR b, someone loses 1 HP
"""
from __future__ import annotations

import math
import random
from typing import Callable

import pygame

from . import pixelfont
from .app import App, ExamRecord, Scene
from .battle import Battle, RoundResult
from .palette import (
    CYAN, DEEP, GREEN, INK, LIME, MAGENTA, OCTO, ORANGE, PINK, SILVER, SKY, SLATE, STEEL,
    WHITE, YELLOW, mix,
)
from .rules import Strategy, average_win_probability, clearly_above_classical, s_standard_error, s_value
from .sprites import CARD_W, answer_card, question_card
from .ui import ADVANCE_KEYS, Button, bar, panel
from .world import ALICE_X, BOB_X, CANVAS_H, CANVAS_W, DOME_H, FLOOR_Y, WALL_X, Classroom, _bezier

ROUND_TIME = 4.0                      # seconds per round at 1x
SPEEDS = ((1.0, "1x"), (4.0, "4x"), (16.0, "16x"), (0.0, "MAX"))   # 0 = as fast as possible
MAX_ROUNDS_PER_FRAME = 2
AUTO_RAMP = ((3, 1), (11, 2))         # after N rounds shift up to speed index, unless the player chose one

U_ARMS_OUT, U_DROP, U_HELD, U_ARMS_IN = 0.16, 0.19, 0.26, 0.34
U_ANSWER, U_FLY, U_VERDICT = 0.46, 0.56, 0.70

_HOLD = ((ALICE_X - 36, 166), (BOB_X + 20, 166))        # where each question card is held
_SIGN = ((ALICE_X - CARD_W // 2, 132), (BOB_X - CARD_W // 2, 132))   # where answers are held up
_ORB = ((ALICE_X + 31, 174), (BOB_X - 31, 174))         # each student's half of the entangled pair
_RING_FACE = (44, 32, 84)


def _ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _ease_in_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


class FightScene(Scene):
    def __init__(self, app: App, strategy: Strategy, mode: str, plan: str,
                 on_done: Callable[[ExamRecord], None], detail: str = "") -> None:
        super().__init__(app)
        self.strategy = strategy
        self.mode = mode
        self.quantum = mode == "quantum"
        self.plan = plan                 # short form for the scoreboard
        self.detail = detail or plan     # longer form for the end-of-exam report
        self.on_done = on_done
        self.room = Classroom("quantum" if self.quantum else "classical")
        self.battle = Battle(strategy)
        self.phase = "intro"             # intro -> rounds -> finale -> report
        self.t = 0.0
        self.speed_i = 0
        self.player_set_speed = False
        self.paused = False
        self.result: RoundResult | None = None
        self.u = 0.0
        self.resolved = True
        self.shown = self._snapshot()    # tallies as displayed (updated at each verdict)
        self.record: ExamRecord | None = None
        self.particles: list[list] = []
        self.splats: list[list] = []
        self.shake = 0.0
        self.team_flash = 0.0
        self.mood_time = 0.0
        self.boss_frac = 1.0
        self.team_frac = 1.0
        self._layer = pygame.Surface((CANVAS_W, CANVAS_H))
        self.speed_buttons = [
            Button((378 + i * 25, 4, 23, 13), label, keys=(pygame.K_1 + i,)) for i, (_s, label) in enumerate(SPEEDS)
        ]
        self.continue_button = Button((190, 184, 100, 20), "CONTINUE", keys=ADVANCE_KEYS, color=(40, 120, 84))

    # -- round flow -----------------------------------------------------------
    def _snapshot(self) -> dict:
        b = self.battle
        return {"wins": b.wins, "losses": b.losses,
                "played": [row[:] for row in b.played], "passed": [row[:] for row in b.passed]}

    def _next_round(self) -> None:
        if not self.player_set_speed:
            for rounds, index in AUTO_RAMP:
                if self.battle.rounds >= rounds:
                    self.speed_i = max(self.speed_i, index)
        self.result = self.battle.play_round()
        self.u = 0.0
        self.resolved = False

    def _resolve(self, quiet: bool = False) -> None:
        """The verdict lands: update the scoreboard and play the hit."""
        self.resolved = True
        self.shown = self._snapshot()
        octo = self.room.octopus
        if self.result.won:
            octo.hit()
            octo.mood, self.mood_time = "ouch", 0.28
            if not quiet:
                self.room.alice.cheer()
                self.room.bob.cheer()
                for _ in range(9):
                    angle, speed = random.uniform(0, math.tau), random.uniform(35, 95)
                    self.particles.append([octo.x, octo.y, math.cos(angle) * speed, math.sin(angle) * speed,
                                           0.45, random.choice((WHITE, CYAN, YELLOW))])
        else:
            self.team_flash = 0.3
            octo.mood, self.mood_time = "smug", 0.5
            if not quiet:
                self.shake = 0.22
                self.room.alice.flinch()
                self.room.bob.flinch()
                for cx in (ALICE_X, BOB_X):
                    for _ in range(3):
                        self.splats.append([cx + random.randint(-40, 40), FLOOR_Y - random.randint(40, DOME_H - 8),
                                            random.randint(5, 10), 0.9])
        del self.particles[:-60]
        del self.splats[:-24]

    def _finish(self) -> None:
        b = self.battle
        self.phase, self.t = "finale", 0.0
        self.record = ExamRecord(self.mode, self.detail, b.rounds, b.wins, b.victory)
        self.app.progress.exams.append(self.record)
        octo = self.room.octopus
        octo.arm_ext = [0.0, 0.0]
        octo.mood, self.mood_time = ("ko", 99.0) if b.victory else ("smug", 99.0)

    # -- events ---------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> None:
        if self.phase == "report":
            if self.continue_button.handle(event):
                self.on_done(self.record)
            return
        for i, button in enumerate(self.speed_buttons):
            if button.handle(event):
                self.speed_i, self.player_set_speed = i, True
        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            self.speed_i, self.player_set_speed = (self.speed_i + 1) % len(SPEEDS), True
        if event.type == pygame.KEYDOWN and event.key == pygame.K_p:
            self.paused = not self.paused

    # -- update ---------------------------------------------------------------
    def update(self, dt: float) -> None:
        room, octo = self.room, self.room.octopus
        room.update(dt)
        self.t += dt
        self.shake = max(0.0, self.shake - dt)
        self.team_flash = max(0.0, self.team_flash - dt)
        self.mood_time -= dt
        if self.mood_time <= 0 and self.phase in ("intro", "rounds"):
            octo.mood = "calm"
        for p in self.particles:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt
        self.particles = [p for p in self.particles if p[4] > 0]
        for s in self.splats:
            s[3] -= dt
        self.splats = [s for s in self.splats if s[3] > 0]
        b = self.battle
        shown_boss = (b.boss_hp_max - self.shown["wins"]) / b.boss_hp_max
        shown_team = (b.team_hp_max - self.shown["losses"]) / b.team_hp_max
        self.boss_frac += (shown_boss - self.boss_frac) * min(1.0, dt * 12)
        self.team_frac += (shown_team - self.team_frac) * min(1.0, dt * 12)

        if self.phase == "intro":
            if self.t > 1.8:
                self.phase = "rounds"
                self._next_round()
        elif self.phase == "rounds" and not self.paused:
            speed = SPEEDS[self.speed_i][0]
            if speed == 0.0:
                if not self.resolved:
                    self._resolve(quiet=True)
                for _ in range(MAX_ROUNDS_PER_FRAME):
                    if b.over:
                        break
                    self.result = b.play_round()
                    self._resolve(quiet=True)
                self.u = 1.0
                octo.arm_ext = [0.0, 0.0]
                if b.over:
                    self._finish()
            else:
                self.u += dt * speed / ROUND_TIME
                if not self.resolved and self.u >= U_VERDICT:
                    self._resolve()
                if self.u >= 1.0:
                    if b.over:
                        self._finish()
                    else:
                        self._next_round()
                if self.phase == "rounds":
                    ext = self._arm_ext(self.u)
                    octo.arm_ext = [ext, ext]
                    octo.look = -1.0 if self.u < 0.10 else (1.0 if self.u < U_DROP else 0.0)
        elif self.phase == "finale":
            if b.victory and int(self.t * 3) != int((self.t - dt) * 3):
                room.alice.cheer()
                room.bob.cheer()
            if self.t > 2.6:
                self.phase = "report"

    @staticmethod
    def _arm_ext(u: float) -> float:
        if u < U_ARMS_OUT:
            return _ease_out(u / U_ARMS_OUT)
        if u < U_DROP:
            return 1.0
        if u < U_ARMS_IN:
            return 1.0 - _ease_in_out((u - U_DROP) / (U_ARMS_IN - U_DROP))
        return 0.0

    # -- drawing: the room ----------------------------------------------------
    def _question_pos(self, i: int) -> tuple[int, int]:
        octo = self.room.octopus
        if self.u < U_DROP:
            tip = octo.arm_tip(i)
            return int(tip[0]) - CARD_W // 2, int(tip[1]) - 4
        start = (octo.arm_targets[i][0] - CARD_W // 2, octo.arm_targets[i][1] - 4)
        k = _ease_out((self.u - U_DROP) / (U_HELD - U_DROP))
        return (int(start[0] + (_HOLD[i][0] - start[0]) * k), int(start[1] + (_HOLD[i][1] - start[1]) * k))

    def _answer_pos(self, i: int) -> tuple[int, int] | None:
        if self.u < U_ANSWER or self.u >= U_VERDICT:
            return None
        sx, sy = _SIGN[i]
        if self.u < U_FLY:
            pop = 1.0 - _ease_out((self.u - U_ANSWER) / 0.03)
            return sx, sy + int(pop * 8)
        octo = self.room.octopus
        end = (octo.x + (-20 if i == 0 else 20) - CARD_W // 2, octo.y - 4)
        ctrl = ((sx + end[0]) / 2, min(sy, end[1]) - 40)
        x, y = _bezier((sx, sy), ctrl, end, _ease_in_out((self.u - U_FLY) / (U_VERDICT - U_FLY)))
        return int(x), int(y)

    def _angles(self) -> tuple[float, float]:
        """The two measuring angles this round's questions picked (quantum mode)."""
        return self.strategy.alice[self.result.x], self.strategy.bob[self.result.y]

    def _draw_pair(self, target: pygame.Surface, labels: bool) -> None:
        """The entangled pair: one glowing half per student, each inside a measuring ring."""
        r, u = self.result, self.u
        if u >= U_VERDICT + 0.14:
            return                                   # this round's pair has been used up
        time = self.room.backdrop.time
        measured = u >= U_ANSWER
        if not measured:
            # A shimmer joins the two halves until they are measured. It carries no message:
            # it only marks that the two outcomes will be correlated.
            for px in range(_ORB[0][0] + 13, _ORB[1][0] - 12, 4):
                if abs(px - WALL_X) <= 26:
                    continue                         # hidden behind the wall
                py = _ORB[0][1] + int(round(math.sin(px * 0.09 + time * 6.0) * 3))
                target.set_at((px, py), MAGENTA if (px // 4) % 2 else CYAN)
                target.set_at((px + 1, py), MAGENTA if (px // 4) % 2 else CYAN)
        for i, (cx, cy) in enumerate(_ORB):
            accent = (self.room.alice.accent, self.room.bob.accent)[i]
            if u >= U_HELD:                          # the ring swings to the angle the question picked
                angle = self._angles()[i]
                turn = math.radians(angle * _ease_out((u - U_HELD) / 0.10))
                ux, uy = math.cos(turn), -math.sin(turn)
                pygame.draw.circle(target, INK, (cx, cy), 12)
                pygame.draw.circle(target, _RING_FACE, (cx, cy), 11)
                pygame.draw.circle(target, accent, (cx, cy), 11, 1)
                pygame.draw.line(target, WHITE, (cx - ux * 9, cy - uy * 9), (cx + ux * 9, cy + uy * 9))
                if labels:
                    pixelfont.draw(target, f"{angle:g}°", (cx, cy + 14), WHITE, align="center", shadow=INK)
            if measured:
                bit = (r.a, r.b)[i]
                flash = (u - U_ANSWER) / 0.05
                if flash < 1.0:
                    pygame.draw.circle(target, WHITE, (cx, cy), int(3 + flash * 9), 1)
                pygame.draw.circle(target, YELLOW if bit else CYAN, (cx, cy), 3)
            else:
                pygame.draw.circle(target, MAGENTA, (cx, cy), 4 + int(math.sin(time * 9.0 + i) > 0))
                pygame.draw.circle(target, WHITE, (cx, cy), 2)

    def _draw_room(self, target: pygame.Surface) -> None:
        room, r = self.room, self.result
        animating = self.phase == "rounds" and r is not None and SPEEDS[self.speed_i][0] != 0.0
        labels = animating and SPEEDS[self.speed_i][0] <= 4.0
        room.draw_back(target)
        if animating and self.quantum:
            self._draw_pair(target, labels)
        if animating and self.u >= U_HELD:           # cards being held sit inside the glass
            for i, bit in enumerate((r.x, r.y)):
                target.blit(question_card(bit), _HOLD[i])
                if labels:
                    pixelfont.draw(target, "xy"[i], (_HOLD[i][0] + CARD_W // 2, _HOLD[i][1] - 10), YELLOW,
                                   align="center", shadow=INK)
        room.draw_front(target)
        if animating:
            if self.u < U_HELD:                      # cards on their way in ride the arms
                for i, bit in enumerate((r.x, r.y)):
                    target.blit(question_card(bit), self._question_pos(i))
            for i, (bit, diver) in enumerate(((r.a, room.alice), (r.b, room.bob))):
                pos = self._answer_pos(i)
                if pos is not None:
                    target.blit(answer_card(bit, diver.accent), pos)
                    if labels and self.u < U_FLY:
                        pixelfont.draw(target, "ab"[i], (pos[0] + CARD_W // 2, pos[1] - 10), diver.accent,
                                       align="center", shadow=INK)
        for x, y, radius, life in self.splats:       # ink on the glass shrinks away
            rr = max(1, int(radius * min(1.0, life / 0.5)))
            pygame.draw.circle(target, INK, (x, y), rr)
            pygame.draw.circle(target, INK, (x - rr // 2, y + rr), max(1, rr // 2))
            target.fill(INK, (x + rr // 3, y, 2, rr + 4))
        for x, y, _vx, _vy, life, color in self.particles:
            size = 3 if life > 0.25 else 2
            target.fill(color, (int(x), int(y), size, size))

    # -- drawing: the heads-up display ---------------------------------------
    def _caption(self) -> tuple[str, tuple[int, int, int]] | None:
        r, speed = self.result, SPEEDS[self.speed_i][0]
        if self.phase != "rounds" or r is None or speed == 0.0:
            return None
        if self.u >= U_VERDICT:
            verdict, color = ("PASS", LIME) if r.won else ("FAIL", ORANGE)
            mark = "✓" if r.won else "✗"
            if speed > 4.0:
                return f"{mark} {verdict}", color
            relation = "equal" if r.won else "not equal"
            return (f"x∧y = {r.x}∧{r.y} = {r.x & r.y}     a⊕b = {r.a}⊕{r.b} = {r.a ^ r.b}     "
                    f"{relation}:  {mark} {verdict}"), color
        if speed > 1.0:
            return None
        if self.quantum:
            if self.u < U_HELD:
                return f"A fresh entangled pair is shared.  Prof. Ink hands out  x = {r.x}  and  y = {r.y}.", WHITE
            if self.u < U_ANSWER:
                alice, bob = self._angles()
                return f"The question sets the dial:  Alice measures at {alice:g}°,  Bob at {bob:g}°.", WHITE
            return f"Each measures their own half and answers with the result:  a = {r.a},  b = {r.b}.", WHITE
        if self.u < U_ANSWER:
            return f"Prof. Ink hands out the questions:  x = {r.x} to Alice,  y = {r.y} to Bob.", WHITE
        return f"Each answers without seeing the other's question:  a = {r.a},  b = {r.b}.", WHITE

    def _draw_top(self, target: pygame.Surface) -> None:
        b = self.battle
        panel(target, (4, 3, 112, 16), DEEP, YELLOW)
        pixelfont.draw(target, "PASS IF  x∧y = a⊕b", (60, 7), YELLOW, align="center")
        pixelfont.draw(target, "PROF. INK", (240, 2), WHITE, align="center", shadow=INK)
        bar(target, (170, 12, 140, 8), self.boss_frac, OCTO)
        pixelfont.draw(target, str(b.boss_hp_max - self.shown["wins"]), (314, 12), WHITE, shadow=INK)
        for i, button in enumerate(self.speed_buttons):
            button.selected = i == self.speed_i
            button.draw(target, self.app.mouse)
        if self.paused and self.phase == "rounds":
            if int(self.t * 2.5) % 2 == 0:
                pixelfont.draw(target, "PAUSED", (374, 7), YELLOW, align="right", shadow=INK)
        else:
            pixelfont.draw(target, "SPEED", (374, 7), WHITE, align="right", shadow=INK)
        caption = self._caption()
        if caption is not None:
            text, color = caption
            width = pixelfont.text_width(text) + 14
            panel(target, (CANVAS_W // 2 - width // 2, 23, width, 15), DEEP, color, alpha=225)
            pixelfont.draw(target, text, (CANVAS_W // 2, 27), color, align="center")

    def _draw_gauge(self, target: pygame.Surface) -> None:
        """One bar, two readings: pass rate along the top, the matching S value beside it."""
        x0, y, width = 132, 233, 200
        to_x = lambda rate: x0 + int(round((max(0.5, min(1.0, rate)) - 0.5) / 0.5 * width))
        wins, losses = self.shown["wins"], self.shown["losses"]
        n = wins + losses
        rate = wins / n if n else 0.0
        s = s_value(rate) if n else 0.0
        violating = clearly_above_classical(wins, n)     # above 2 by more than luck explains
        pixelfont.draw(target, "PASS RATE", (134, 219), SILVER)
        pixelfont.draw(target, f"{rate:.1%}" if n else "--", (194, 219), WHITE)
        s_text = f"S = {s:.2f} ±{s_standard_error(wins, n):.2f}" if n else "S = --"
        pixelfont.draw(target, s_text, (332, 219), MAGENTA if violating else CYAN, align="right")
        pygame.draw.rect(target, INK, (x0 - 1, y - 1, width + 2, 10))
        target.fill(STEEL, (x0, y, width, 8))
        x75, x80, x85 = to_x(0.75), to_x(0.80), to_x(math.cos(math.pi / 8) ** 2)
        target.fill((58, 44, 96), (x75, y, x0 + width - x75, 8))      # beyond the classical limit
        if n:
            px = to_x(rate)
            target.fill(SKY, (x0, y, min(px, x75) - x0, 8))
            if px > x75:      # past the classical limit: magenta only once it is more than luck
                target.fill(MAGENTA if violating else CYAN, (x75, y, px - x75, 8))
        target.fill(WHITE, (x75, y - 3, 1, 14))
        target.fill(MAGENTA, (x85, y - 3, 1, 14))
        pixelfont.draw(target, "▼", (x80, y - 9), YELLOW, align="center")
        pixelfont.draw(target, "classical limit", (x75 - 3, 246), WHITE, align="right")
        pixelfont.draw(target, "quantum limit", (x85 + 4, 246), MAGENTA)
        pixelfont.draw(target, "▼ 80% needed to beat Prof. Ink", (x0 + width // 2, 257), YELLOW, align="center")

    def _draw_pairs(self, target: pygame.Surface) -> None:
        """Pass rate for each of the four question pairs."""
        pixelfont.draw(target, "BY QUESTION PAIR", (416, 219), SILVER, align="center")
        for c in (0, 1):
            pixelfont.draw(target, f"y={c}", (405 + c * 44, 229), SKY, align="center")
        for r in (0, 1):
            pixelfont.draw(target, f"x={r}", (361, 241 + r * 13), PINK)
            for c in (0, 1):
                rect = pygame.Rect(384 + c * 44, 239 + r * 13, 42, 12)
                played = self.shown["played"][r][c]
                if played:
                    rate = self.shown["passed"][r][c] / played
                    fill = mix((96, 38, 56), (28, 88, 70), rate)
                    label, color = f"{rate:.0%}", (LIME if rate >= 0.7 else (PINK if rate <= 0.3 else YELLOW))
                else:
                    fill, label, color = STEEL, "--", SLATE
                pygame.draw.rect(target, INK, rect.inflate(2, 2), border_radius=2)
                target.fill(fill, rect)
                pixelfont.draw(target, label, (rect.centerx, rect.y + 2), color, align="center")

    def _draw_bottom(self, target: pygame.Surface) -> None:
        b = self.battle
        panel(target, (2, 216, 476, 53), DEEP, SLATE)
        team_color = WHITE if self.team_flash > 0 and int(self.team_flash * 30) % 2 == 0 else LIME
        pixelfont.draw(target, "TEAM", (9, 219), team_color)
        bar(target, (34, 219, 66, 8), self.team_frac, team_color if self.team_flash > 0 else GREEN)
        pixelfont.draw(target, str(b.team_hp_max - self.shown["losses"]), (104, 219), WHITE)
        rounds = self.shown["wins"] + self.shown["losses"]
        pixelfont.draw(target, f"ROUND {rounds}", (9, 232), WHITE)
        pixelfont.draw(target, f"PASS {self.shown['wins']}", (9, 243), LIME)
        pixelfont.draw(target, f"FAIL {self.shown['losses']}", (66, 243), ORANGE)
        pixelfont.draw(target, self.plan, (9, 255), SILVER)
        target.fill(SLATE, (126, 219, 1, 44))
        target.fill(SLATE, (354, 219, 1, 44))
        self._draw_gauge(target)
        self._draw_pairs(target)

    def _report_text(self) -> str:
        rec = self.record
        average = average_win_probability(self.strategy)
        if self.quantum:
            no_signal = (" No message crossed the wall: each answer alone is a fair coin. Only the way "
                         "the two answers line up is quantum.")
            if not self.app.progress.show_pass_rates:      # puzzle mode: report what was measured only
                if rec.victory:
                    return "This run beat the 80% pass mark, which no classical plan does on average." + no_signal
                return (f"This run passed {rec.win_rate:.1%} and the pass mark is 80%. Check the four question "
                        "pairs below: the three 'match' pairs want a small gap between the dials, and the "
                        "x = 1, y = 1 pair wants a large one.")
            if rec.victory and average > 0.8:
                return (f"These angles pass {average:.1%} of rounds on average, more than any classical plan "
                        "can." + no_signal)
            if rec.victory:
                return f"A lucky streak! These angles only average {average:.1%}, so most exams with them will fail."
            if average > 0.8:
                return f"Unlucky! These angles average {average:.1%}, enough to win most exams. Run it again."
            if average > 0.75 + 1e-9:
                return (f"These angles average {average:.1%}: above the classical 75%, but short of the 80% "
                        "pass mark. Keep turning the dials.")
            return (f"These angles average {average:.1%}, no better than a classical plan. Aim for a small gap "
                    "on the three 'match' pairs and a large gap on the x = 1, y = 1 pair.")
        passes = round(average * 4)
        if rec.victory:
            return ("A lucky streak! This plan still averages only 75%. Finishing a whole exam above "
                    "the 80% pass mark happens about 1 time in 15.")
        if passes == 3:
            luck = " This run landed a little above that by luck." if rec.win_rate > 0.75 else ""
            return ("This plan passes 3 of the 4 question pairs, so in the long run it averages 75%, "
                    "which is S = 2. No classical plan passes all 4, so none averages more." + luck +
                    " The pass mark is 80%.")
        return ("This plan passes only 1 of the 4 question pairs, so it averages 25%. The best "
                "classical plans pass 3 of 4. Try another one!")

    def _draw_report(self, target: pygame.Surface) -> None:
        rec = self.record
        won = rec.victory
        accent = LIME if won else ORANGE
        panel(target, (70, 28, 340, 182), DEEP, accent, alpha=246)
        pixelfont.draw(target, "EXAM PASSED!" if won else "EXAM FAILED", (240, 36), accent, 2, align="center", shadow=INK)
        rate = rec.win_rate
        rows = (
            ("Plan", f"{self.detail}   ({self.mode})"),
            ("Rounds", f"{rec.rounds}     passed {rec.wins}     failed {rec.rounds - rec.wins}"),
            ("Pass rate", f"{rate:.1%}"),
            ("S", f"4 × (pass rate - fail rate) = {s_value(rate):.2f} ±{s_standard_error(rec.wins, rec.rounds):.2f}"),
        )
        for i, (name, value) in enumerate(rows):
            pixelfont.draw(target, name, (84, 62 + i * 12), SILVER)
            pixelfont.draw(target, value, (146, 62 + i * 12), WHITE)
        target.fill(SLATE, (84, 112, 312, 1))
        for i, line in enumerate(pixelfont.wrap(self._report_text(), 310)):
            pixelfont.draw(target, line, (84, 119 + i * 11), WHITE)
        self.continue_button.draw(target, self.app.mouse)

    def draw(self, target: pygame.Surface) -> None:
        self._draw_room(self._layer)
        dx = int(math.sin(self.shake * 70) * 2) if self.shake > 0 else 0
        target.blit(self._layer, (dx, 0))
        self._draw_top(target)
        self._draw_bottom(target)
        if self.phase == "intro":
            panel(target, (118, 110, 244, 52), DEEP, YELLOW, alpha=235)
            pixelfont.draw(target, "EXAM START!", (240, 118), YELLOW, 3, align="center", shadow=INK)
            pixelfont.draw(target, "SPACE or 1-4: speed        P: pause", (240, 146), WHITE, align="center")
        elif self.phase == "finale":
            won = self.battle.victory
            y = 118 - int((1.0 - _ease_out(self.t / 0.35)) * 60)
            text, color = ("EXAM PASSED!", LIME) if won else ("EXAM FAILED", ORANGE)
            width = pixelfont.text_width(text, 3) + 28
            panel(target, (240 - width // 2, y - 8, width, 38), DEEP, color, alpha=235)
            pixelfont.draw(target, text, (240, y), color, 3, align="center", shadow=INK)
        elif self.phase == "report":
            self._draw_report(target)
