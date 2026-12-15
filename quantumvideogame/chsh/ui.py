"""Small UI kit: panels, buttons, bars and the dialogue box."""
from __future__ import annotations

import pygame

from . import pixelfont
from .palette import (
    CYAN, DEEP, INK, NAVY, SILVER, SLATE, STEEL, WHITE, YELLOW, Color, mix,
)

ADVANCE_KEYS = (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER)


def panel(target: pygame.Surface, rect, fill: Color = DEEP, border: Color = SLATE, alpha: int = 255) -> None:
    """A rounded box with a dark outline and a one-pixel coloured border."""
    rect = pygame.Rect(rect)
    if alpha < 255:
        box = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(box, (*INK, alpha), box.get_rect(), border_radius=4)
        pygame.draw.rect(box, (*border, alpha), box.get_rect().inflate(-2, -2), border_radius=3)
        pygame.draw.rect(box, (*fill, alpha), box.get_rect().inflate(-4, -4), border_radius=2)
        target.blit(box, rect.topleft)
        return
    pygame.draw.rect(target, INK, rect, border_radius=4)
    pygame.draw.rect(target, border, rect.inflate(-2, -2), border_radius=3)
    pygame.draw.rect(target, fill, rect.inflate(-4, -4), border_radius=2)


def bar(target: pygame.Surface, rect, fraction: float, color: Color, back: Color = INK) -> None:
    """A health-style bar. fraction is clamped to 0..1."""
    rect = pygame.Rect(rect)
    pygame.draw.rect(target, INK, rect, border_radius=2)
    inner = rect.inflate(-2, -2)
    target.fill(back, inner)
    width = int(round(inner.w * max(0.0, min(1.0, fraction))))
    if width > 0:
        target.fill(color, (inner.x, inner.y, width, inner.h))
        target.fill(mix(color, WHITE, 0.45), (inner.x, inner.y, width, 1))


class Button:
    """A clickable button. Give it key codes to make it work from the keyboard too."""

    def __init__(self, rect, label: str, keys: tuple[int, ...] = (), color: Color = NAVY,
                 text: Color = WHITE, scale: int = 1) -> None:
        self.rect = pygame.Rect(rect)
        self.label = label
        self.keys = keys
        self.color = color
        self.text = text
        self.scale = scale
        self.enabled = True
        self.selected = False     # drawn highlighted (for toggles)
        self._down = False

    def handle(self, event: pygame.event.Event) -> bool:
        """Return True when this event activates the button."""
        if not self.enabled:
            return False
        if event.type == pygame.KEYDOWN and event.key in self.keys:
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._down = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            hit = self._down and self.rect.collidepoint(event.pos)
            self._down = False
            return hit
        return False

    def draw(self, target: pygame.Surface, mouse: tuple[int, int]) -> None:
        hover = self.enabled and self.rect.collidepoint(mouse)
        fill = self.color
        border = SLATE
        text = self.text
        if not self.enabled:
            fill, text = STEEL, SLATE
        elif self.selected:
            fill, border, text = YELLOW, WHITE, INK
        elif hover:
            fill, border = mix(self.color, WHITE, 0.22), CYAN
        rect = self.rect.move(0, 1) if (self._down and hover) else self.rect
        pygame.draw.rect(target, INK, rect.move(0, 1), border_radius=4)      # drop shadow
        panel(target, rect, fill, border)
        y = rect.centery - (pixelfont.GLYPH_ROWS * self.scale) // 2
        pixelfont.draw(target, self.label, (rect.centerx, y), text, self.scale, align="center")


class DialogueBox:
    """Bottom-of-screen speech box with a portrait and typewriter text."""

    RECT = pygame.Rect(6, 204, 468, 62)
    CHARS_PER_SECOND = 55.0

    def __init__(self) -> None:
        self.speaker = ""
        self.color: Color = WHITE
        self.portrait: pygame.Surface | None = None
        self.lines: list[str] = []
        self._shown = 0.0
        self._total = 0
        self._time = 0.0

    def say(self, speaker: str, text: str, color: Color, portrait: pygame.Surface | None) -> None:
        self.speaker, self.color, self.portrait = speaker, color, portrait
        self.lines = pixelfont.wrap(text, self.RECT.w - 76)
        self._total = sum(len(line) for line in self.lines)
        self._shown = 0.0

    @property
    def finished(self) -> bool:
        return self._shown >= self._total

    def finish(self) -> None:
        self._shown = float(self._total)

    def update(self, dt: float) -> None:
        self._time += dt
        self._shown = min(float(self._total), self._shown + dt * self.CHARS_PER_SECOND)

    def draw(self, target: pygame.Surface) -> None:
        r = self.RECT
        panel(target, r, DEEP, self.color)
        frame = pygame.Rect(r.x + 6, r.y + 6, 50, 50)
        pygame.draw.rect(target, INK, frame, border_radius=3)
        pygame.draw.rect(target, (44, 98, 162), frame.inflate(-2, -2), border_radius=2)
        if self.portrait is not None:
            clip = target.get_clip()
            target.set_clip(frame.inflate(-2, -2))
            target.blit(self.portrait, self.portrait.get_rect(center=frame.center))
            target.set_clip(clip)
        x = frame.right + 8
        pixelfont.draw(target, self.speaker, (x, r.y + 6), self.color)
        budget = int(self._shown)
        y = r.y + 18
        for line in self.lines:
            if budget <= 0:
                break
            pixelfont.draw(target, line[:budget], (x, y), WHITE)
            budget -= len(line)
            y += 10
        if self.finished and int(self._time * 2.5) % 2 == 0:
            pixelfont.draw(target, "SPACE", (r.right - 8, r.bottom - 13), SILVER, align="right")
