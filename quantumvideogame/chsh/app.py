"""Window, main loop and scene switching.

Everything is drawn on a small 480x270 canvas and scaled up to the window in
whole-number steps, which is what gives the game its chunky pixels.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import pygame

from .world import CANVAS_H, CANVAS_W

TITLE = "Spooky Exam: a CHSH game"
FPS = 60
FADE_TIME = 0.18


@dataclass
class ExamRecord:
    """What happened in one finished exam."""

    mode: str            # "classical" or "quantum"
    plan: str            # short description of the strategy used
    rounds: int
    wins: int
    victory: bool

    @property
    def win_rate(self) -> float:
        return self.wins / self.rounds if self.rounds else 0.0


@dataclass
class Progress:
    """What the player has done so far this session."""

    exams: list[ExamRecord] = field(default_factory=list)
    plans_seen: set = field(default_factory=set)      # classical plans looked at in the huddle
    seen_intro: bool = False
    seen_classical_wall: bool = False                 # watched the 'classical limit' scene
    seen_quantum_intro: bool = False
    seen_ending: bool = False
    last_plan: tuple = ((0, 0), (0, 0))               # (alice rule, bob rule) last chosen
    quantum_angles: tuple = ((0.0, 0.0), (0.0, 0.0))  # (alice angles, bob angles) in degrees
    show_pass_rates: bool = True                      # Quantum Lab: show predicted pass rates

    def best(self, mode: str) -> ExamRecord | None:
        records = [e for e in self.exams if e.mode == mode]
        return max(records, key=lambda e: e.win_rate) if records else None


class Scene:
    """Base class: one screen of the game."""

    def __init__(self, app: "App") -> None:
        self.app = app

    def handle_event(self, event: pygame.event.Event) -> None: ...
    def update(self, dt: float) -> None: ...
    def draw(self, target: pygame.Surface) -> None: ...


class App:
    def __init__(self, window_scale: int | None = None) -> None:
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.canvas = pygame.Surface((CANVAS_W, CANVAS_H))
        self.window = pygame.display.set_mode(self._initial_size(window_scale), pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        self.progress = Progress()
        self.mouse = (-1, -1)            # mouse position in canvas pixels
        self.running = True
        self.on_escape: Callable[[], None] | None = None   # what ESC does outside the title
        self.scene: Scene | None = None
        self._next: Scene | None = None
        self._fade = 0.0                 # 0 = clear, 1 = black
        self._veil = pygame.Surface((CANVAS_W, CANVAS_H))
        self._veil.fill((10, 12, 24))

    # -- window ---------------------------------------------------------------
    @staticmethod
    def _initial_size(window_scale: int | None) -> tuple[int, int]:
        if window_scale is None:
            try:
                desk_w, desk_h = pygame.display.get_desktop_sizes()[0]
            except (pygame.error, IndexError):
                desk_w, desk_h = 1280, 720
            window_scale = max(1, min(int(desk_w * 0.92) // CANVAS_W, int(desk_h * 0.86) // CANVAS_H))
        return CANVAS_W * window_scale, CANVAS_H * window_scale

    def _viewport(self) -> pygame.Rect:
        """Where the canvas lands in the window: centred, whole-number scale if it fits."""
        win_w, win_h = self.window.get_size()
        scale = min(win_w / CANVAS_W, win_h / CANVAS_H)
        if scale >= 1:
            scale = int(scale)
        w, h = max(1, int(CANVAS_W * scale)), max(1, int(CANVAS_H * scale))
        return pygame.Rect((win_w - w) // 2, (win_h - h) // 2, w, h)

    def _to_canvas(self, pos: tuple[int, int]) -> tuple[int, int]:
        view = self._viewport()
        return ((pos[0] - view.x) * CANVAS_W // view.w, (pos[1] - view.y) * CANVAS_H // view.h)

    # -- scenes ---------------------------------------------------------------
    def go(self, scene: Scene) -> None:
        """Switch scene with a short fade (instant for the very first scene)."""
        if self.scene is None:
            self.scene = scene
        else:
            self._next = scene

    @property
    def switching(self) -> bool:
        return self._next is not None

    # -- loop -----------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            pygame.display.toggle_fullscreen()
            return
        if (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and self.on_escape is not None
                and not getattr(self.scene, "handles_escape", False)):
            if not self.switching:
                self.on_escape()
            return
        if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            pos = self._to_canvas(event.pos)
            self.mouse = pos
            event = pygame.event.Event(event.type, {**event.dict, "pos": pos})
        if self.scene is not None and not self.switching:
            self.scene.handle_event(event)

    def update(self, dt: float) -> None:
        if self._next is not None:
            self._fade = min(1.0, self._fade + dt / FADE_TIME)
            if self._fade >= 1.0:
                self.scene, self._next = self._next, None
        elif self._fade > 0:
            self._fade = max(0.0, self._fade - dt / FADE_TIME)
        if self.scene is not None:
            self.scene.update(dt)

    def draw(self) -> None:
        if self.scene is not None:
            self.scene.draw(self.canvas)
        if self._fade > 0:
            self._veil.set_alpha(int(255 * self._fade))
            self.canvas.blit(self._veil, (0, 0))

    def present(self) -> None:
        view = self._viewport()
        self.window.fill((10, 12, 24))
        self.window.blit(pygame.transform.scale(self.canvas, view.size), view.topleft)
        pygame.display.flip()

    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for event in pygame.event.get():
                self.handle_event(event)
            self.update(dt)
            self.draw()
            self.present()
        pygame.quit()
