"""The underwater classroom: sea backdrop, glass domes, the wall, Professor Ink."""
from __future__ import annotations

import math
import random

import pygame

from . import pixelfont
from .palette import (
    CYAN, GREEN, INK, LIME, OCTO, OCTO_DARK, OCTO_LIGHT, ORANGE, PINK, SAND, SAND_DARK,
    SAND_DEEP, SEA_CLASSICAL, SEA_QUANTUM, SILVER, SLATE, STEEL, SUCKER, TEAL, WHITE,
    YELLOW, MAGENTA, Color, mix,
)

CANVAS_W, CANVAS_H = 480, 270

# Layout shared by every scene that shows the classroom.
FLOOR_Y = 198                 # where feet and dome bases rest
ALICE_X, BOB_X = 110, 370     # centres of the two domes
WALL_X, WALL_TOP = 240, 112   # centre and top of the dividing wall
OCTO_POS = (240, 76)          # centre of Professor Ink's head
DOME_W, DOME_H = 116, 92


def _bezier(p0, p1, p2, u: float) -> tuple[float, float]:
    v = 1.0 - u
    return (
        v * v * p0[0] + 2 * v * u * p1[0] + u * u * p2[0],
        v * v * p0[1] + 2 * v * u * p1[1] + u * u * p2[1],
    )


# ----------------------------------------------------------------------------
# Backdrop
# ----------------------------------------------------------------------------
class Backdrop:
    """Sea, light rays, sand, swaying weed and rising bubbles."""

    def __init__(self, realm: str = "classical", seed: int = 7) -> None:
        self.realm = realm
        self.time = 0.0
        self._rng = random.Random(seed)
        self._sea = SEA_QUANTUM if realm == "quantum" else SEA_CLASSICAL
        self._static = self._paint_static()
        self._rays = self._paint_rays()
        self._weeds = [(x, self._rng.randint(7, 13), self._rng.uniform(0, 6.28))
                       for x in (10, 22, 34, 448, 460, 472)]
        self._bubbles: list[list[float]] = []
        self._bubble_in = 0.0
        # Glowing plankton only drift through the quantum realm.
        self._motes = [(self._rng.randint(0, CANVAS_W), self._rng.randint(24, FLOOR_Y - 6),
                        self._rng.uniform(0, 6.28)) for _ in range(46)] if realm == "quantum" else []

    def _paint_static(self) -> pygame.Surface:
        surf = pygame.Surface((CANVAS_W, CANVAS_H))
        rng = self._rng
        bands = len(self._sea)
        band_h = FLOOR_Y / bands
        for i, color in enumerate(self._sea):
            y0 = int(i * band_h)
            surf.fill(color, (0, y0, CANVAS_W, int(band_h) + 2))
            if i:   # two dithered rows soften each band edge
                prev = self._sea[i - 1]
                for x in range(0, CANVAS_W, 2):
                    surf.set_at((x, y0), prev)
                    surf.set_at((x + 1, y0 + 1), prev)
        # Far-off rocks and kelp, barely darker than the water.
        far = mix(self._sea[-1], INK, 0.28)
        for cx, w, h in ((0, 70, 64), (60, 50, 34), (430, 60, 52), (480, 64, 78), (300, 44, 22), (176, 40, 18)):
            pygame.draw.polygon(surf, far, [(cx - w // 2, FLOOR_Y), (cx - w // 4, FLOOR_Y - h),
                                            (cx + w // 8, FLOOR_Y - h + 6), (cx + w // 2, FLOOR_Y)])
        # Sand.
        surf.fill(SAND, (0, FLOOR_Y, CANVAS_W, CANVAS_H - FLOOR_Y))
        surf.fill(mix(SAND, WHITE, 0.35), (0, FLOOR_Y, CANVAS_W, 1))
        surf.fill(SAND_DARK, (0, FLOOR_Y + 10, CANVAS_W, CANVAS_H - FLOOR_Y - 10))
        for x in range(0, CANVAS_W, 2):   # dithered edge between the two sand tones
            surf.set_at((x, FLOOR_Y + 9), SAND_DARK)
        for _ in range(160):
            x, y = rng.randint(0, CANVAS_W - 1), rng.randint(FLOOR_Y + 2, CANVAS_H - 1)
            surf.set_at((x, y), SAND_DEEP if y > FLOOR_Y + 9 else SAND_DARK)
        for x, w in ((40, 20), (188, 14), (286, 18), (420, 16)):   # pebbles
            pygame.draw.ellipse(surf, INK, (x - 1, FLOOR_Y - 5, w + 2, 9))
            pygame.draw.ellipse(surf, STEEL, (x, FLOOR_Y - 4, w, 7))
            pygame.draw.ellipse(surf, SLATE, (x + 2, FLOOR_Y - 4, w - 6, 3))
        if self.realm == "quantum":
            tint = pygame.Surface((CANVAS_W, CANVAS_H - FLOOR_Y))
            tint.fill((60, 40, 120))
            surf.blit(tint, (0, FLOOR_Y), special_flags=pygame.BLEND_RGB_MULT)
        return surf

    def _paint_rays(self) -> pygame.Surface:
        surf = pygame.Surface((CANVAS_W, FLOOR_Y), pygame.SRCALPHA)
        color = (190, 120, 255) if self.realm == "quantum" else (200, 235, 255)
        for x0, w0, x1, w1, alpha in ((70, 30, -10, 70, 16), (190, 22, 130, 60, 11),
                                      (330, 36, 300, 90, 14), (440, 18, 420, 50, 10)):
            pygame.draw.polygon(surf, (*color, alpha), [(x0, 0), (x0 + w0, 0), (x1 + w1, FLOOR_Y), (x1, FLOOR_Y)])
        return surf

    def update(self, dt: float) -> None:
        self.time += dt
        self._bubble_in -= dt
        if self._bubble_in <= 0:
            self._bubble_in = random.uniform(0.25, 0.9)
            self._bubbles.append([random.uniform(0, CANVAS_W), FLOOR_Y + 2.0, random.choice((1, 1, 2, 2, 3)),
                                  random.uniform(14, 30), random.uniform(0, 6.28)])
        for b in self._bubbles:
            b[1] -= b[3] * dt
        self._bubbles = [b for b in self._bubbles if b[1] > -6]

    def draw(self, target: pygame.Surface) -> None:
        target.blit(self._static, (0, 0))
        target.blit(self._rays, (int(math.sin(self.time * 0.25) * 6), 0))
        for x, y, phase in self._motes:
            glow = math.sin(self.time * 1.7 + phase)
            if glow > 0.1:
                px = int(x + math.sin(self.time * 0.4 + phase) * 4)
                target.set_at((px, y), CYAN if phase > 3.14 else MAGENTA)
                if glow > 0.8:
                    target.set_at((px + 1, y), WHITE)
        for x, segments, phase in self._weeds:
            for i in range(segments):
                sway = math.sin(self.time * 1.3 + phase + i * 0.45) * i * 0.42
                color = GREEN if i % 2 else TEAL
                target.fill(color, (int(x + sway), FLOOR_Y - 3 - i * 4, 3, 4))
                if i % 3 == 1:
                    target.fill(LIME if self.realm != "quantum" else CYAN, (int(x + sway) + 3, FLOOR_Y - 2 - i * 4, 2, 2))
        for x, y, r, _speed, phase in self._bubbles:
            px, py = int(x + math.sin(self.time * 2 + phase) * 2), int(y)
            if r <= 1:
                target.set_at((px, py), (200, 236, 255))
            else:
                pygame.draw.circle(target, (190, 232, 255), (px, py), r, 1)
                target.set_at((px - 1, py - 1), WHITE)


# ----------------------------------------------------------------------------
# Domes and the wall
# ----------------------------------------------------------------------------
def make_dome() -> tuple[pygame.Surface, pygame.Surface]:
    """Return (back, front): the glass behind the student and the shine in front."""
    w, h = DOME_W, DOME_H
    size = (w + 12, h + 9)
    back = pygame.Surface(size, pygame.SRCALPHA)
    front = pygame.Surface(size, pygame.SRCALPHA)
    ox = 6
    glass = pygame.Surface((w, h), pygame.SRCALPHA)       # top half of a tall ellipse
    pygame.draw.ellipse(glass, (190, 236, 255, 30), (0, 0, w, h * 2))
    back.blit(glass, (ox, 0))
    rim = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.ellipse(rim, (214, 246, 255, 230), (0, 0, w, h * 2), 1)
    pygame.draw.arc(rim, (255, 255, 255, 190), (7, 7, w - 14, h * 2 - 14), math.radians(118), math.radians(160), 2)
    pygame.draw.arc(rim, (255, 255, 255, 120), (7, 7, w - 14, h * 2 - 14), math.radians(166), math.radians(174), 2)
    pygame.draw.arc(rim, (255, 255, 255, 70), (5, 5, w - 10, h * 2 - 10), math.radians(24), math.radians(44), 1)
    front.blit(rim, (ox, 0))
    # Metal base ring with rivets.
    pygame.draw.rect(front, INK, (0, h - 1, w + 12, 9), border_radius=2)
    pygame.draw.rect(front, STEEL, (1, h, w + 10, 7), border_radius=1)
    front.fill(SLATE, (2, h, w + 8, 2))
    for x in range(6, w + 8, 12):
        front.set_at((x, h + 4), SILVER)
    return back, front


def make_wall() -> pygame.Surface:
    """The wall between the students, with the exam's one rule nailed to it."""
    w, h = 44, FLOOR_Y - WALL_TOP + 4
    surf = pygame.Surface((w + 8, h), pygame.SRCALPHA)
    rng = random.Random(3)
    surf.fill(INK, (4, 4, w, h - 4))
    row_h = 7
    for row in range((h - 4) // row_h + 1):
        y = 5 + row * row_h
        offset = 0 if row % 2 else -6
        x = 5 + offset
        while x < w + 3:
            bw = 11
            x0, x1 = max(x, 5), min(x + bw, w + 3)
            if x1 > x0:
                shade = mix(STEEL, SLATE, rng.choice((0.0, 0.18, 0.36)))
                surf.fill(shade, (x0, y, x1 - x0, row_h - 1))
                surf.fill(mix(shade, WHITE, 0.14), (x0, y, x1 - x0, 1))
            x += bw + 1
    # Cap stone.
    pygame.draw.rect(surf, INK, (0, 0, w + 8, 7), border_radius=2)
    pygame.draw.rect(surf, SLATE, (1, 1, w + 6, 5), border_radius=1)
    surf.fill(SILVER, (2, 1, w + 4, 1))
    # A little moss and coral so it looks lived in.
    for x, y, color in ((6, 6, GREEN), (7, 7, GREEN), (44, 6, TEAL), (43, 7, GREEN), (9, h - 7, PINK),
                        (10, h - 8, PINK), (11, h - 7, ORANGE), (42, h - 6, PINK), (41, h - 8, ORANGE)):
        surf.fill(color, (x, y, 2, 2))
    # Sign.
    sx, sy, sw, sh = 1, 34, w + 6, 25
    pygame.draw.rect(surf, INK, (sx, sy, sw, sh), border_radius=2)
    pygame.draw.rect(surf, SAND_DARK, (sx + 1, sy + 1, sw - 2, sh - 2), border_radius=1)
    surf.fill(SAND, (sx + 2, sy + 2, sw - 4, 2))
    pixelfont.draw(surf, "NO", (sx + sw // 2, sy + 4), INK, align="center")
    pixelfont.draw(surf, "TALKING", (sx + sw // 2, sy + 14), INK, align="center")
    for nx in (sx + 3, sx + sw - 4):
        surf.set_at((nx, sy + 3), SILVER)
    return surf


class Classroom:
    """Everything in the room, drawn in two layers so scenes can slip cards between."""

    def __init__(self, realm: str = "classical") -> None:
        from .sprites import Diver   # local import: sprites does not need world
        self.realm = realm
        self.backdrop = Backdrop(realm)
        self.octopus = Octopus()
        self.alice = Diver("alice", ALICE_X, FLOOR_Y)
        self.bob = Diver("bob", BOB_X, FLOOR_Y)
        self._dome_back, self._dome_front = make_dome()
        self._wall = make_wall()

    def update(self, dt: float) -> None:
        self.backdrop.update(dt)
        self.octopus.update(dt)
        self.alice.update(dt)
        self.bob.update(dt)

    def draw_back(self, target: pygame.Surface) -> None:
        """Sea, glass, wall and students."""
        self.backdrop.draw(target)
        for x in (ALICE_X, BOB_X):
            target.blit(self._dome_back, (x - self._dome_back.get_width() // 2, FLOOR_Y - DOME_H))
        target.blit(self._wall, (WALL_X - self._wall.get_width() // 2, WALL_TOP))
        self.alice.draw(target)
        self.bob.draw(target)

    def draw_front(self, target: pygame.Surface) -> None:
        """Dome shine, name plates and Professor Ink, over whatever is inside the domes."""
        for x, name, color in ((ALICE_X, "ALICE", self.alice.accent), (BOB_X, "BOB", self.bob.accent)):
            target.blit(self._dome_front, (x - self._dome_front.get_width() // 2, FLOOR_Y - DOME_H))
            pixelfont.draw(target, name, (x, FLOOR_Y + 9), color, align="center", shadow=INK)
        self.octopus.draw(target)
        self.octopus.draw_arms(target)


# ----------------------------------------------------------------------------
# Professor Ink
# ----------------------------------------------------------------------------
class Octopus:
    """The teacher. Drawn from circles and ellipses so it can wave and react."""

    def __init__(self, pos: tuple[int, int] = OCTO_POS) -> None:
        self.x, self.y = pos
        self.time = 0.0
        self.mood = "calm"                 # calm | smug | ouch | ko
        self.look = 0.0                    # -1 looks at Alice, +1 at Bob
        self._look_now = 0.0
        self.flash = 0.0                   # > 0 while flashing white from a hit
        self.blink_in = 2.0
        self.arm_ext = [0.0, 0.0]          # how far each delivery arm reaches (0..1)
        self.arm_targets = [(ALICE_X, FLOOR_Y - DOME_H - 4), (BOB_X, FLOOR_Y - DOME_H - 4)]
        self.sink = 0.0                    # slumps down when knocked out

    def hit(self) -> None:
        self.flash = 0.16

    def update(self, dt: float) -> None:
        self.time += dt
        self.flash = max(0.0, self.flash - dt)
        self.blink_in -= dt
        if self.blink_in < -0.12:
            self.blink_in = random.uniform(1.8, 5.0)
        self._look_now += (self.look - self._look_now) * min(1.0, dt * 10)
        if self.mood == "ko":
            self.sink = min(10.0, self.sink + dt * 14)

    # -- geometry -------------------------------------------------------------
    def _bob(self) -> float:
        if self.mood == "ko":
            return self.sink
        return math.sin(self.time * 2.0) * 1.6

    def _arm_points(self, i: int, ext: float) -> list[tuple[float, float]]:
        side = -1 if i == 0 else 1
        start = (self.x + side * 22, self.y + 8 + self._bob())
        end = self.arm_targets[i]
        ctrl = ((start[0] + end[0]) / 2, min(start[1], end[1]) - 34)
        steps = max(2, int(40 * ext))
        return [_bezier(start, ctrl, end, ext * k / (steps - 1)) for k in range(steps)]

    def arm_tip(self, i: int) -> tuple[float, float]:
        return self._arm_points(i, max(0.02, self.arm_ext[i]))[-1]

    # -- drawing --------------------------------------------------------------
    def _tentacle(self, target, points, r0: float, r1: float, body: Color, dark: Color, sucker: Color | None):
        n = len(points)
        for k, (x, y) in enumerate(points):   # outline pass first so segments merge into one shape
            r = r0 + (r1 - r0) * k / max(1, n - 1)
            pygame.draw.circle(target, INK, (int(x), int(y)), int(r + 1.5))
        for k, (x, y) in enumerate(points):
            r = r0 + (r1 - r0) * k / max(1, n - 1)
            pygame.draw.circle(target, dark, (int(x), int(y)), max(1, int(r + 0.5)))
            pygame.draw.circle(target, body, (int(x), int(y) - 1), max(1, int(r - 0.5)))
        if sucker is not None:
            for k in range(2, n - 1, 3):
                x, y = points[k]
                target.set_at((int(x), int(y) + 1), sucker)

    def draw_arms(self, target: pygame.Surface) -> None:
        """Delivery arms, drawn separately so they can pass in front of things."""
        body, dark = (WHITE, SILVER) if self.flash > 0 else (OCTO, OCTO_DARK)
        for i in (0, 1):
            if self.arm_ext[i] > 0.03:
                self._tentacle(target, self._arm_points(i, self.arm_ext[i]), 5.0, 3.0, body, dark, SUCKER)

    def draw(self, target: pygame.Surface) -> None:
        flashing = self.flash > 0
        body, dark, light = (WHITE, SILVER, WHITE) if flashing else (OCTO, OCTO_DARK, OCTO_LIGHT)
        bob = self._bob()
        cx, cy = self.x, int(self.y + bob)
        t = self.time * (0.25 if self.mood == "ko" else 1.0)

        # Six resting tentacles draped over the wall, three a side.
        base_y = cy + 15
        for k, (bx, spread, drop, phase) in enumerate((
            (-18, -30, 22, 0.0), (-11, -17, 33, 1.7), (-4, -5, 40, 3.1),
            (4, 5, 40, 4.4), (11, 17, 33, 0.9), (18, 30, 22, 2.5),
        )):
            points = []
            for j in range(13):
                u = j / 12
                wave = math.sin(u * 4.2 + t * 1.7 + phase) * 3.2 * u
                curl = -(u ** 3) * 9 if abs(spread) > 20 else 0.0     # outer tips curl up
                points.append((cx + bx + spread * u + wave, base_y + drop * u * (1.5 - 0.5 * u) + curl))
            self._tentacle(target, points, 6.0, 2.0, body, dark, SUCKER if k % 2 == 0 else None)

        # Head.
        pygame.draw.ellipse(target, INK, (cx - 29, cy - 23, 58, 46))
        pygame.draw.ellipse(target, dark, (cx - 28, cy - 22, 56, 44))
        pygame.draw.ellipse(target, body, (cx - 28, cy - 22, 53, 41))
        pygame.draw.ellipse(target, light, (cx - 19, cy - 17, 13, 6))
        if not flashing:
            for sx, sy in ((14, -13), (19, -8), (10, -17)):
                target.fill(dark, (cx + sx, cy + sy, 2, 2))

        # Mortarboard.
        top = cy - 23
        pygame.draw.rect(target, INK, (cx - 9, top - 3, 18, 7), border_radius=1)
        pygame.draw.polygon(target, INK, [(cx - 19, top - 3), (cx, top - 10), (cx + 19, top - 3), (cx, top + 3)])
        pygame.draw.polygon(target, STEEL, [(cx - 15, top - 3), (cx, top - 8), (cx + 15, top - 3), (cx, top + 1)])
        pygame.draw.line(target, YELLOW, (cx, top - 4), (cx + 14, top - 2))
        pygame.draw.line(target, YELLOW, (cx + 14, top - 2), (cx + 14, top + 5))
        target.fill(ORANGE, (cx + 13, top + 5, 3, 3))

        # Eyes behind round spectacles.
        look_x = int(round(self._look_now * 2))
        for side in (-1, 1):
            ex, ey = cx + side * 11, cy + 1
            pygame.draw.ellipse(target, INK, (ex - 7, ey - 8, 14, 16))
            pygame.draw.ellipse(target, WHITE, (ex - 6, ey - 7, 12, 14))
            if self.mood == "ko":
                pygame.draw.line(target, INK, (ex - 3, ey - 3), (ex + 3, ey + 3), 2)
                pygame.draw.line(target, INK, (ex - 3, ey + 3), (ex + 3, ey - 3), 2)
            elif self.blink_in < 0 or self.mood == "ouch":
                pygame.draw.ellipse(target, body, (ex - 6, ey - 7, 12, 14))
                pygame.draw.line(target, INK, (ex - 5, ey + 1), (ex + 4, ey + 1), 2)
            else:
                pygame.draw.ellipse(target, INK, (ex - 3 + look_x, ey - 3, 6, 8))
                target.fill(WHITE, (ex - 2 + look_x, ey - 2, 2, 2))
                if self.mood == "smug":      # half-lowered lids
                    pygame.draw.rect(target, body, (ex - 6, ey - 8, 12, 5))
                    pygame.draw.line(target, INK, (ex - 6, ey - 3), (ex + 5, ey - 3))
            pygame.draw.ellipse(target, YELLOW, (ex - 8, ey - 9, 16, 18), 1)
        pygame.draw.line(target, YELLOW, (cx - 3, cy), (cx + 2, cy))

        # Mouth.
        my = cy + 14
        if self.mood == "ouch":
            pygame.draw.ellipse(target, INK, (cx - 3, my - 2, 6, 6))
        elif self.mood == "ko":
            for k in range(-5, 6):
                target.set_at((cx + k, my + (1 if (k // 2) % 2 else 0)), INK)
        elif self.mood == "smug":
            pygame.draw.arc(target, INK, (cx - 7, my - 7, 14, 10), math.radians(200), math.radians(340), 2)
        else:
            pygame.draw.arc(target, INK, (cx - 4, my - 5, 8, 7), math.radians(200), math.radians(340), 1)
