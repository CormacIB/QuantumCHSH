# Spooky Exam: a CHSH game

A small pixel-art game built on the CHSH game from `CHSH game.pdf`.

Professor Ink (an octopus) sets an exam. Each round he hands Alice a bit `x` and Bob a bit `y`.
They each answer with one bit (`a`, `b`) and pass the round when `x AND y = a XOR b`.
They can agree on a plan beforehand but cannot talk during the exam.
You are their coach: you choose the plan, then watch the exam play out as a boss fight.

Each pass costs Professor Ink 1 HP (he has 120). Each fail costs the team 1 HP (they have 30).
So the team must pass more than 80% of rounds.

- The best classical plan passes 75% of rounds, and wins an exam only by luck (about 1 time in 15).
- An entangled pair measured at the right angles passes about 85.4%, and wins about 96% of exams.

## How a playthrough goes

1. **Intro.** Professor Ink explains the rule.
2. **The huddle.** Pick one of the 16 classical plans and sit the exam. It fails.
3. **The Quantum Lab.** Alice and Bob share an entangled pair. Set four measuring angles with the dials.
4. **The quantum exam.** With good angles the team wins, and the results screen compares the two.

A full run takes about five minutes.

## Running it

You need Python 3.10 or newer.

Windows:

```
py -m pip install -r requirements.txt
py main.py
```

macOS or Linux:

```
python3 -m pip install -r requirements.txt
python3 main.py
```

`requirements.txt` installs `pygame-ce` and `numpy`. If you already have plain `pygame` 2.x installed, the game
runs on that too; do not install both in the same environment.

The window opens at the largest whole-number size that fits your screen. `python main.py --scale 2` forces a size.

## Controls

| Where | Input | Does |
|---|---|---|
| Anywhere | F11 | Fullscreen |
| Anywhere | Esc | Back to the title (quits from the title) |
| Story | Space, Enter or click | Next line |
| Huddle | Click the 0/1 buttons, or keys 1 to 4 | Change Alice's and Bob's answers |
| Huddle | Click a square in the 16-plan map | Load that plan |
| Huddle | Q | Go to the Quantum Lab (once unlocked) |
| Quantum Lab | Drag a dial, scroll over it, or click - and + | Turn that dial in 7.5° steps |
| Quantum Lab | Tab or keys 1 to 4, then arrow keys | Select a dial and turn it |
| Quantum Lab | P | Show or hide the predicted pass rates |
| Quantum Lab | H, R, C | Next hint, reset the dials, back to the classical huddle |
| Huddle and lab | Space or Enter | Start the exam |
| Exam | Space, or keys 1 to 4 | Change speed (1x, 4x, 16x, MAX) |
| Exam | P | Pause, to talk through a round |

## The Quantum Lab

- The pair is `(|00> + |11>)/sqrt(2)`. A fresh pair is used every round.
- Each dial sets the angle one student measures at for one question. The bright bar is the measuring direction.
- Measured at the same angle the two answers always match. A gap apart, they match with chance `cos²(gap)`.
- Each answer alone is a 50/50 coin flip whatever the other dial does, so nothing is sent through the wall.
- With **pass rates on**, the table and curve show the exact chance of passing each question pair.
  With **pass rates off**, you see only the gaps and have to work the chances out, or find them by sitting exams.
- The best angles are 0° and 45° for Alice, 22.5° and -22.5° for Bob. The three hints lead there.

## Reading the exam screen

- **Pass rate** is passes divided by rounds so far.
- **S** is `4 × (pass rate - fail rate)`, the definition used in the PDF. Classical plans average `|S| ≤ 2`;
  the quantum limit is `2√2 ≈ 2.83`.
- The **±** after S is one standard error: how far luck alone can move S in a run of that length.
  S turns magenta only when it is above 2 by more than three standard errors.
- **By question pair** shows the pass rate for each `(x, y)`. A classical plan always has one pair at 0%.
  Good quantum angles put all four near 85%.

## Files

| File | What it holds |
|---|---|
| `main.py` | Entry point |
| `chsh/rules.py` | The win rule, classical plans, S and its standard error |
| `chsh/quantum.py` | The entangled pair: state vector, measurement, Born-rule sampling |
| `chsh/battle.py` | The exam as an HP race |
| `chsh/flow.py` | Order of screens and all dialogue text |
| `chsh/scene_*.py` | Title, story, huddle, Quantum Lab, exam and results screens |
| `chsh/world.py`, `chsh/sprites.py` | Pixel art, all drawn in code |
| `chsh/pixelfont.py` | The bitmap font, including the maths symbols |
| `tests/` | Checks on the classical analysis, the quantum core and the fight odds |

Run the tests from this folder with `python -m unittest discover tests`.

## Not included

- Sound.
- An Observer that collapses the pair, other Bell states, or more than one boss.
- A standalone `.exe`.

The game was developed on macOS and has not been tried on Windows yet.
