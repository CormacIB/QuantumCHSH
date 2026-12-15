"""Known-answer checks for the quantum core.

Run from the game folder with:    python -m unittest discover tests

Why these cases: each one is a statement you could derive on paper for the
state (|00> + |11>)/sqrt(2). The simulation never uses the closed forms, so
agreement here means the projection code is doing the physics correctly.
"""
import random
import unittest
from math import cos, pi, radians, sqrt

import numpy as np

from chsh.battle import Battle
from chsh.quantum import (
    OPTIMAL, QUANTUM_BEST, QuantumStrategy, alice_alone, angle_gap, bob_alone, joint_probabilities,
    match_probability, wrap_angle,
)
from chsh.rules import QUESTION_PAIRS, average_win_probability, round_won, s_value

ANGLES = [-90.0, -67.5, -45.0, -22.5, 0.0, 7.5, 22.5, 30.0, 45.0, 60.0, 67.5, 90.0, 123.0]


class BornRule(unittest.TestCase):
    def test_probabilities_are_a_distribution(self):
        for a in ANGLES:
            for b in ANGLES:
                p = joint_probabilities(a, b)
                self.assertTrue((p >= 0).all())
                self.assertAlmostEqual(p.sum(), 1.0, places=12)

    def test_match_chance_is_cos_squared_of_the_gap(self):
        """The paper-and-pencil result: P(a = b) = cos^2(thetaA - thetaB)."""
        for a in ANGLES:
            for b in ANGLES:
                self.assertAlmostEqual(match_probability(a, b), cos(radians(a - b)) ** 2, places=12)
                self.assertAlmostEqual(match_probability(a, b), cos(radians(angle_gap(a, b))) ** 2, places=12)

    def test_same_angle_always_matches_and_perpendicular_never_does(self):
        for a in ANGLES:
            self.assertAlmostEqual(match_probability(a, a), 1.0, places=12)
            self.assertAlmostEqual(match_probability(a, a + 90.0), 0.0, places=12)

    def test_a_direction_is_a_line_not_an_arrow(self):
        """Turning a dial by 180 degrees changes nothing, so (-90, 90] covers every setting."""
        for a in ANGLES:
            for b in ANGLES:
                np.testing.assert_allclose(joint_probabilities(a + 180.0, b), joint_probabilities(a, b), atol=1e-12)
                np.testing.assert_allclose(joint_probabilities(wrap_angle(a), b), joint_probabilities(a, b), atol=1e-12)


class NoSignalling(unittest.TestCase):
    def test_one_players_dial_never_changes_the_other_players_odds(self):
        """The wall holds: each answer alone is a fair coin whatever the other side does.

        If this failed, Bob could send Alice a message by turning his dial, and the
        'no talking' rule would be broken by the pair itself.
        """
        for a in ANGLES:
            for b in ANGLES:
                np.testing.assert_allclose(alice_alone(a, b), [0.5, 0.5], atol=1e-12)
                np.testing.assert_allclose(bob_alone(a, b), [0.5, 0.5], atol=1e-12)


class ChshValues(unittest.TestCase):
    def test_all_dials_at_zero_is_only_as_good_as_classical(self):
        """Entanglement alone buys nothing: same angles means always match, so (1, 1) always fails."""
        plan = QuantumStrategy((0.0, 0.0), (0.0, 0.0))
        self.assertEqual([round(plan.win_probability(x, y), 12) for x, y in QUESTION_PAIRS], [1.0, 1.0, 1.0, 0.0])
        self.assertAlmostEqual(average_win_probability(plan), 0.75, places=12)

    def test_optimal_angles_win_every_question_pair_equally(self):
        """0/45 for Alice and 22.5/-22.5 for Bob: cos^2(pi/8) on all four pairs, S = 2*sqrt(2)."""
        for x, y in QUESTION_PAIRS:
            self.assertAlmostEqual(OPTIMAL.win_probability(x, y), cos(pi / 8) ** 2, places=12)
        self.assertAlmostEqual(s_value(average_win_probability(OPTIMAL)), 2 * sqrt(2), places=12)

    def test_no_angles_beat_the_quantum_limit(self):
        """Adversarial: 20,000 random dial settings, none may pass more often than cos^2(pi/8)."""
        rng = random.Random(1964)
        best = 0.0
        for _ in range(20000):
            plan = QuantumStrategy((rng.uniform(-90, 90), rng.uniform(-90, 90)),
                                   (rng.uniform(-90, 90), rng.uniform(-90, 90)))
            best = max(best, average_win_probability(plan))
        self.assertLessEqual(best, QUANTUM_BEST + 1e-9)
        self.assertGreater(best, 0.84)      # and the search does get close to it


class Sampling(unittest.TestCase):
    def test_sampled_answers_follow_the_probabilities(self):
        rng = random.Random(7)
        trials = 40000
        wins = alice_ones = 0
        for _ in range(trials):
            x, y = rng.getrandbits(1), rng.getrandbits(1)
            a, b = OPTIMAL.answer(x, y, rng)
            wins += round_won(x, y, a, b)
            alice_ones += a
        self.assertAlmostEqual(wins / trials, QUANTUM_BEST, delta=0.008)
        self.assertAlmostEqual(alice_ones / trials, 0.5, delta=0.01)

    def test_optimal_angles_beat_professor_ink_almost_every_time(self):
        """The whole point of the game: 85.4% per round wins about 96% of exams."""
        rng = random.Random(11)
        exams = 600
        victories = 0
        for _ in range(exams):
            battle = Battle(OPTIMAL, rng=rng)
            while not battle.over:
                battle.play_round()
            victories += battle.victory
        self.assertAlmostEqual(victories / exams, 0.958, delta=0.03)


if __name__ == "__main__":
    unittest.main()
