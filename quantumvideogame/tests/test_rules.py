"""Known-answer checks for the classical CHSH analysis.

Run from the game folder with:    python -m unittest discover tests

Why these cases: they are the claims the game makes out loud to the player,
so if one of them were wrong the game would be teaching the wrong thing.
"""
import random
import unittest
from math import comb

from chsh.battle import BOSS_HP, TEAM_HP, Battle
from chsh.rules import (
    QUESTION_PAIRS, ClassicalStrategy, all_classical_strategies, average_win_probability,
    round_won, s_value,
)


class WinRule(unittest.TestCase):
    def test_truth_table(self):
        """x AND y == a XOR b: match on three question pairs, differ on (1, 1)."""
        for x, y in QUESTION_PAIRS:
            for a in (0, 1):
                for b in (0, 1):
                    must_differ = (x, y) == (1, 1)
                    self.assertEqual(round_won(x, y, a, b), (a != b) == must_differ)


class ClassicalBound(unittest.TestCase):
    def test_no_plan_beats_three_in_four(self):
        """The heart of the PDF: all 16 fixed plans, none passes more than 3 pairs."""
        rates = sorted(average_win_probability(s) for s in all_classical_strategies())
        self.assertEqual(rates, [0.25] * 8 + [0.75] * 8)

    def test_always_same_answer_is_optimal(self):
        """The PDF's winning strategy (a = b = 0, or a = b = 1) reaches 75%, S = 2."""
        for bit in (0, 1):
            plan = ClassicalStrategy((bit, bit), (bit, bit))
            self.assertEqual(average_win_probability(plan), 0.75)
        self.assertEqual(s_value(0.75), 2.0)


class ExamOdds(unittest.TestCase):
    def test_boss_fight_separates_classical_from_quantum(self):
        """The HP numbers must make 75% lose almost always and 85.4% win almost always."""
        def chance_to_win(p: float) -> float:
            # The team wins when it has at most TEAM_HP - 1 fails in the first BOSS_HP + TEAM_HP - 1 rounds.
            n = BOSS_HP + TEAM_HP - 1
            return sum(comb(n, k) * (1 - p) ** k * p ** (n - k) for k in range(TEAM_HP))
        self.assertLess(chance_to_win(0.75), 0.08)
        self.assertGreater(chance_to_win(0.8536), 0.95)

    def test_simulated_exams_match_the_formula(self):
        """Adversarial check on the fight loop itself: play 4000 exams and count lucky wins."""
        rng = random.Random(2024)
        plan = ClassicalStrategy()
        victories = 0
        for _ in range(4000):
            battle = Battle(plan, rng=rng)
            while not battle.over:
                battle.play_round()
            victories += battle.victory
        self.assertAlmostEqual(victories / 4000, 0.068, delta=0.015)


if __name__ == "__main__":
    unittest.main()
