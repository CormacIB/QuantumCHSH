"""The quantum strategy for the CHSH game, simulated with a state vector.

Before the exam Alice and Bob share the entangled pair

    |psi> = (|00> + |11>) / sqrt(2)          (Alice holds the first qubit, Bob the second)

During the exam each of them measures only their own qubit. The question they
receive does one thing: it picks the ANGLE they measure at. The outcome of the
measurement (0 or 1) is the bit they answer with.

Measuring at angle theta asks "is the qubit along |0_theta> or along |1_theta>?" where

    |0_theta> =  cos(theta)|0> + sin(theta)|1>
    |1_theta> = -sin(theta)|0> + cos(theta)|1>

The Born rule gives the chance of each pair of answers (a, b):

    P(a, b) = | ( <a_thetaA| (x) <b_thetaB| ) |psi> |^2

For this state the algebra collapses to P(a = b) = cos^2(thetaA - thetaB). The
code below does NOT use that shortcut: it does the projection numerically, and
the tests check the shortcut against it.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from functools import cached_property
from math import cos, pi

import numpy as np

from .rules import QUESTION_PAIRS, answers_must_match

# Amplitudes of |00>, |01>, |10>, |11> (index = 2 * Alice's bit + Bob's bit).
BELL_STATE = np.array([1.0, 0.0, 0.0, 1.0]) / np.sqrt(2.0)

# The best possible angles, in degrees: (angle for question 0, angle for question 1).
OPTIMAL_ALICE = (0.0, 45.0)
OPTIMAL_BOB = (22.5, -22.5)
QUANTUM_BEST = cos(pi / 8) ** 2      # about 0.8536, the highest pass rate physics allows


def measurement_basis(angle_deg: float) -> np.ndarray:
    """2x2 matrix whose rows are <0_theta| and <1_theta|."""
    t = np.radians(angle_deg)
    return np.array([[np.cos(t), np.sin(t)],
                     [-np.sin(t), np.cos(t)]])


def joint_probabilities(alice_deg: float, bob_deg: float, state: np.ndarray = BELL_STATE) -> np.ndarray:
    """P[a][b]: the chance Alice reads a and Bob reads b, from the Born rule."""
    # kron stacks the four product bras <a|(x)<b| as rows, in the order 00, 01, 10, 11.
    bras = np.kron(measurement_basis(alice_deg), measurement_basis(bob_deg))
    amplitudes = bras @ state
    return (np.abs(amplitudes) ** 2).reshape(2, 2)


def match_probability(alice_deg: float, bob_deg: float) -> float:
    """Chance the two answers are equal."""
    p = joint_probabilities(alice_deg, bob_deg)
    return float(p[0, 0] + p[1, 1])


def alice_alone(alice_deg: float, bob_deg: float) -> np.ndarray:
    """Alice's own odds of reading 0 and 1, ignoring Bob's result."""
    return joint_probabilities(alice_deg, bob_deg).sum(axis=1)


def bob_alone(alice_deg: float, bob_deg: float) -> np.ndarray:
    """Bob's own odds of reading 0 and 1, ignoring Alice's result."""
    return joint_probabilities(alice_deg, bob_deg).sum(axis=0)


def angle_gap(alice_deg: float, bob_deg: float) -> float:
    """Smallest angle between the two measuring directions, from 0 to 90 degrees.

    A measuring direction is a line, not an arrow, so theta and theta + 180 are the same.
    """
    d = abs(alice_deg - bob_deg) % 180.0
    return min(d, 180.0 - d)


def wrap_angle(angle_deg: float) -> float:
    """Bring an angle into the range (-90, 90], which covers every measuring direction once."""
    wrapped = (angle_deg + 90.0) % 180.0 - 90.0
    return 90.0 if wrapped == -90.0 else wrapped


def format_angle(angle_deg: float) -> str:
    return f"{angle_deg:g}°"


@dataclass(frozen=True)
class QuantumStrategy:
    """Share one entangled pair per round; the question picks each player's angle.

    alice[x] is the angle Alice measures at when her question is x, and bob[y]
    is Bob's angle for question y. As in the classical plans, Alice's choice is
    looked up from x alone and Bob's from y alone: nothing crosses the wall.
    """

    alice: tuple[float, float] = (0.0, 0.0)
    bob: tuple[float, float] = (0.0, 0.0)

    @cached_property
    def _tables(self) -> dict[tuple[int, int], list[float]]:
        """The four answer probabilities [P(00), P(01), P(10), P(11)] for each question pair."""
        return {(x, y): joint_probabilities(self.alice[x], self.bob[y]).ravel().tolist()
                for x, y in QUESTION_PAIRS}

    def answer(self, x: int, y: int, rng: random.Random) -> tuple[int, int]:
        """Measure one fresh pair: draw (a, b) with the Born-rule probabilities."""
        roll = rng.random()
        for outcome, probability in enumerate(self._tables[(x, y)]):
            roll -= probability
            if roll < 0.0:
                return divmod(outcome, 2)
        return 1, 1     # only reached through rounding when roll started within 1e-16 of 1

    def win_probability(self, x: int, y: int) -> float:
        p00, p01, p10, p11 = self._tables[(x, y)]
        return p00 + p11 if answers_must_match(x, y) else p01 + p10

    def label(self) -> str:
        """Short description for the scoreboard, angles in degrees."""
        return f"A {self.alice[0]:g}/{self.alice[1]:g}  B {self.bob[0]:g}/{self.bob[1]:g}"


OPTIMAL = QuantumStrategy(OPTIMAL_ALICE, OPTIMAL_BOB)
