"""The exam as a boss fight.

Each round the team passes costs Professor Ink 1 HP; each round they fail
costs the team 1 HP. With 120 HP against 30 the team needs to pass more than
4 rounds in 5 (80%), which sits between the classical limit (75%) and the
quantum limit (about 85.4%).

Chance of winning the whole fight, computed exactly from the binomial tail:
    75.0% per round (best classical)  ->  about  7%
    85.4% per round (best quantum)    ->  about 96%
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from .rules import Strategy, round_won, s_value

BOSS_HP = 120
TEAM_HP = 30


@dataclass(frozen=True)
class RoundResult:
    x: int
    y: int
    a: int
    b: int
    won: bool


@dataclass
class Battle:
    strategy: Strategy
    boss_hp_max: int = BOSS_HP
    team_hp_max: int = TEAM_HP
    rng: random.Random = field(default_factory=random.Random)

    wins: int = 0
    losses: int = 0
    # Tallies per question pair, indexed [x][y].
    played: list[list[int]] = field(default_factory=lambda: [[0, 0], [0, 0]])
    passed: list[list[int]] = field(default_factory=lambda: [[0, 0], [0, 0]])

    @property
    def rounds(self) -> int:
        return self.wins + self.losses

    @property
    def boss_hp(self) -> int:
        return max(0, self.boss_hp_max - self.wins)

    @property
    def team_hp(self) -> int:
        return max(0, self.team_hp_max - self.losses)

    @property
    def victory(self) -> bool:
        return self.boss_hp == 0

    @property
    def defeat(self) -> bool:
        return self.team_hp == 0

    @property
    def over(self) -> bool:
        return self.victory or self.defeat

    @property
    def win_rate(self) -> float:
        return self.wins / self.rounds if self.rounds else 0.0

    @property
    def s_estimate(self) -> float:
        """S measured from the rounds played so far."""
        return s_value(self.win_rate) if self.rounds else 0.0

    def pair_rate(self, x: int, y: int) -> float | None:
        """Observed pass rate for one question pair, or None if not seen yet."""
        n = self.played[x][y]
        return self.passed[x][y] / n if n else None

    def play_round(self) -> RoundResult:
        """The teacher draws x and y at random, the team answers, HP changes."""
        if self.over:
            raise RuntimeError("the exam is already over")
        x = self.rng.getrandbits(1)
        y = self.rng.getrandbits(1)
        a, b = self.strategy.answer(x, y, self.rng)
        won = round_won(x, y, a, b)
        self.played[x][y] += 1
        if won:
            self.wins += 1
            self.passed[x][y] += 1
        else:
            self.losses += 1
        return RoundResult(x, y, a, b, won)
