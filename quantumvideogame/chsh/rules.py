"""The CHSH game rules and the classical analysis.

Follows 'CHSH game.pdf': the teacher sends bit x to Alice and bit y to Bob,
they answer with bits a and b, and the team wins the round when

    x AND y  ==  a XOR b

Alice and Bob may agree on a plan beforehand but cannot talk during the game.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from itertools import product
from math import sqrt
from typing import Protocol

# The four question pairs (x, y) the teacher can send, each equally likely.
QUESTION_PAIRS: tuple[tuple[int, int], ...] = ((0, 0), (0, 1), (1, 0), (1, 1))

CLASSICAL_BOUND = 2.0          # |S| <= 2 for every classical strategy
QUANTUM_BOUND = 2.0 * sqrt(2)  # the most quantum mechanics allows (about 2.83)


def round_won(x: int, y: int, a: int, b: int) -> bool:
    """The teacher's criterion: x AND y == a XOR b."""
    return (x & y) == (a ^ b)


def answers_must_match(x: int, y: int) -> bool:
    """True when the winning answers are equal (every pair except x = y = 1)."""
    return (x & y) == 0


def s_value(win_rate: float) -> float:
    """S as the PDF defines it: 4 * (P(win) - P(lose))."""
    return 4.0 * (win_rate - (1.0 - win_rate))


def s_standard_error(wins: int, rounds: int) -> float:
    """How far a measured S can sit from the true value by luck alone (one sigma).

    S = 8p - 4 where p is the pass rate, and a pass rate measured over N rounds
    has standard error sqrt(p(1-p)/N). Two phantom passes and two phantom fails
    are added so the error is not reported as zero after a short perfect streak.
    """
    p = (wins + 2) / (rounds + 4)
    return 8.0 * sqrt(p * (1.0 - p) / (rounds + 4))


def clearly_above_classical(wins: int, rounds: int) -> bool:
    """True when the measured S beats the classical bound by more than three sigma.

    Three sigma, not two: a classical team that wins an exam by luck has to finish
    near S = 2.4, which is about two sigma above 2 in a 150-round exam. That is a
    lucky streak, and the game should not call it a violation.
    """
    if rounds < 20:
        return False
    return s_value(wins / rounds) - 3.0 * s_standard_error(wins, rounds) > CLASSICAL_BOUND


class Strategy(Protocol):
    """Anything Alice and Bob can agree on before the game."""

    def answer(self, x: int, y: int, rng: random.Random) -> tuple[int, int]:
        """Return (a, b). Alice's bit may depend only on x, Bob's only on y."""
        ...

    def win_probability(self, x: int, y: int) -> float:
        """Exact chance of winning when the teacher sends (x, y)."""
        ...


@dataclass(frozen=True)
class ClassicalStrategy:
    """A fixed plan: alice[x] is Alice's answer to x, bob[y] is Bob's answer to y.

    The lookup tables make the no-communication rule structural: Alice's
    answer is read using x alone and Bob's using y alone.
    """

    alice: tuple[int, int] = (0, 0)
    bob: tuple[int, int] = (0, 0)

    def answer(self, x: int, y: int, rng: random.Random | None = None) -> tuple[int, int]:
        return self.alice[x], self.bob[y]

    def win_probability(self, x: int, y: int) -> float:
        return 1.0 if round_won(x, y, self.alice[x], self.bob[y]) else 0.0


def average_win_probability(strategy: Strategy) -> float:
    """Win chance over the four equally likely question pairs."""
    return sum(strategy.win_probability(x, y) for x, y in QUESTION_PAIRS) / len(QUESTION_PAIRS)


# The four things one player can do with one question bit.
PLAYER_RULES: tuple[tuple[int, int], ...] = ((0, 0), (0, 1), (1, 0), (1, 1))
PLAYER_RULE_NAMES: dict[tuple[int, int], str] = {
    (0, 0): "always answer 0",
    (0, 1): "copy the question",
    (1, 0): "flip the question",
    (1, 1): "always answer 1",
}


def rule_symbol(rule: tuple[int, int], answer: str, question: str) -> str:
    """Short maths form of a rule, e.g. rule_symbol((0, 1), 'a', 'x') -> 'a=x'."""
    return {
        (0, 0): f"{answer}=0",
        (0, 1): f"{answer}={question}",
        (1, 0): f"{answer}≠{question}",
        (1, 1): f"{answer}=1",
    }[rule]


def plan_label(strategy: "ClassicalStrategy") -> str:
    return f"{rule_symbol(strategy.alice, 'a', 'x')}, {rule_symbol(strategy.bob, 'b', 'y')}"


def all_classical_strategies() -> list[ClassicalStrategy]:
    """All 16 deterministic plans (4 rules for Alice times 4 for Bob)."""
    return [ClassicalStrategy(a, b) for a, b in product(PLAYER_RULES, PLAYER_RULES)]
