"""The order of play: which screen follows which, and what the characters say."""
from __future__ import annotations

from .app import App, ExamRecord
from .battle import BOSS_HP, TEAM_HP
from .quantum import QuantumStrategy
from .rules import ClassicalStrategy, average_win_probability, plan_label
from .scene_fight import FightScene
from .scene_huddle import HuddleScene
from .scene_lab import LabScene
from .scene_results import ResultsScene
from .scene_story import Line, StoryScene
from .scene_title import TitleScene

INTRO = [
    Line("ink", "Welcome to your exam, little divers. I am Professor Ink, and nobody has ever passed.", mood="smug"),
    Line("ink", "Each round I hand Alice a bit x and Bob a bit y. Each of you answers with one bit: "
                "Alice with a, Bob with b.", show="rule"),
    Line("ink", "You pass the round when  x∧y = a⊕b.  In plain words: your answers must MATCH, unless I "
                "hand you both a 1. Then they must DIFFER.", show="rule"),
    Line("ink", "And once we begin, no talking! Alice sees only x. Bob sees only y. That wall is there "
                "for a reason.", mood="smug"),
    Line("alice", "We can still agree on a plan before the exam starts, Bob."),
    Line("bob", f"Right. Each pass costs the Professor 1 HP and each fail costs us 1 HP. He has {BOSS_HP}, "
                f"we have {TEAM_HP}."),
    Line("alice", "So we have to pass more than 4 rounds out of 5. Coach, help us pick a plan!"),
]

QUANTUM_INTRO = [
    Line("alice", "An entangled pair! We make them before the exam: one half for me, one half for you, "
                  "a fresh pair for every round."),
    Line("bob", "When we each measure our half, each result on its own is a coin flip. But the two results "
                "are linked: measured the same way, they always agree."),
    Line("ink", "Coin flips? And a pair like that cannot carry a message from one dome to the other. "
                "Hmph. I allow it.", mood="smug"),
    Line("alice", "The trick is the angle. Each of us turns a dial to choose how to measure, and the "
                  "question we get decides the angle."),
    Line("bob", "Tilt our two dials a gap apart and our answers match with chance cos²(gap). "
                "Coach, find us the right angles!"),
]


def _classical_wall(record: ExamRecord) -> list[Line]:
    """Played once, after the first classical exam: why 75% is the ceiling."""
    rate = f"{record.win_rate:.0%}"
    if record.victory:
        opening = [
            Line("ink", f"What?! {rate}? Impossible... no. Merely improbable. You got lucky, little divers.", mood="ouch"),
            Line("alice", "He has a point, Bob. Our plan only averages 75%. Finishing above 80% over a whole "
                          "exam happens about 1 time in 15."),
        ]
    else:
        opening = [
            Line("ink", f"Ha! {rate}. Try every plan you like, little divers. You will never average better "
                        "than 3 passes in 4.", mood="smug"),
        ]
    return opening + [
        Line("alice", "He is right. Whatever we fix in advance, at least one of the four question pairs "
                      "beats us. So 75% is the ceiling.", show="rule"),
        Line("bob", "That ceiling has a name: Bell's inequality. With S = 4 × (pass rate - fail rate), "
                    "every classical plan averages |S| ≤ 2. A short run can wobble above 2 by luck. A long one cannot."),
        Line("ink", "And my pass mark is 80%. No classical plan gets you there, except by a lucky streak.", mood="smug"),
        Line("bob", "Unless we bring something that isn't classical..."),
    ]


def _ending(record: ExamRecord) -> list[Line]:
    """Played once, after the first real quantum win."""
    return [
        Line("ink", f"{record.win_rate:.0%}?! No plan gets past 75%. I proved it myself!", mood="ouch"),
        Line("alice", "No CLASSICAL plan, Professor. And we never sent a message. My answers alone were "
                      "coin flips, and so were Bob's."),
        Line("bob", "Only the pattern between them was special. They agreed and disagreed in a way that "
                    "no two plans fixed in advance can copy. That is entanglement."),
        Line("ink", "S above 2, in my own classroom. You have violated Bell's inequality. Fine. You pass. "
                    "Both of you."),
    ]


def start(app: App) -> None:
    """Open the game on the title screen."""
    app.on_escape = lambda: title(app)
    title(app)


def title(app: App) -> None:
    app.go(TitleScene(app, on_start=lambda: begin(app)))


def begin(app: App) -> None:
    if app.progress.seen_intro:
        huddle(app)
        return

    def done() -> None:
        app.progress.seen_intro = True
        huddle(app)

    app.go(StoryScene(app, INTRO, done))


# -- classical half -----------------------------------------------------------
def huddle(app: App) -> None:
    unlocked = app.progress.seen_classical_wall
    app.go(HuddleScene(app, on_exam=lambda strategy: classical_exam(app, strategy),
                       on_quantum=(lambda: lab(app)) if unlocked else None))


def classical_exam(app: App, strategy: ClassicalStrategy) -> None:
    app.go(FightScene(app, strategy, "classical", plan_label(strategy),
                      on_done=lambda record: after_classical(app, record)))


def after_classical(app: App, record: ExamRecord) -> None:
    if app.progress.seen_classical_wall:
        huddle(app)
        return

    def done() -> None:
        app.progress.seen_classical_wall = True
        lab(app)

    app.go(StoryScene(app, _classical_wall(record) + QUANTUM_INTRO, done))


# -- quantum half -------------------------------------------------------------
def lab(app: App) -> None:
    app.go(LabScene(app, on_exam=lambda strategy: quantum_exam(app, strategy), on_huddle=lambda: huddle(app)))


def quantum_exam(app: App, strategy: QuantumStrategy) -> None:
    detail = (f"Alice {strategy.alice[0]:g}°/{strategy.alice[1]:g}°,  "
              f"Bob {strategy.bob[0]:g}°/{strategy.bob[1]:g}°")
    app.go(FightScene(app, strategy, "quantum", strategy.label(),
                      on_done=lambda record: after_quantum(app, strategy, record), detail=detail))


def after_quantum(app: App, strategy: QuantumStrategy, record: ExamRecord) -> None:
    # A win only counts as beating Bell's inequality when the angles really average above
    # the pass mark. A lucky win with weak angles goes back to the lab like a loss does.
    earned = record.victory and average_win_probability(strategy) > 0.8
    if not earned:
        lab(app)
    elif app.progress.seen_ending:
        results(app)
    else:
        def done() -> None:
            app.progress.seen_ending = True
            results(app)

        app.go(StoryScene(app, _ending(record), done, realm="quantum"))


def results(app: App) -> None:
    app.go(ResultsScene(app, on_lab=lambda: lab(app), on_huddle=lambda: huddle(app), on_title=lambda: title(app)))
