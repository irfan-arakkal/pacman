"""Colours, sizes and fonts shared by every screen."""

from __future__ import annotations

import pygame

Color = tuple[int, int, int]

WINDOW_SIZE = (960, 720)
HUD_HEIGHT = 56
TITLE = "Voltmaze"

BACKGROUND: Color = (8, 14, 20)
FLOOR: Color = (12, 22, 30)
WALL_FILL: Color = (16, 58, 52)
WALL_EDGE: Color = (60, 220, 170)
TEXT: Color = (220, 236, 230)
TEXT_DIM: Color = (110, 140, 135)
ACCENT: Color = (60, 220, 170)
WARNING: Color = (255, 96, 80)
GOLD: Color = (255, 205, 80)

ROBOT_BODY: Color = (70, 200, 255)
ROBOT_DARK: Color = (12, 40, 60)
CELL: Color = (200, 255, 120)
CORE: Color = (255, 255, 255)
CORE_GLOW: Color = (120, 255, 210)
DRONE_COLORS: tuple[Color, ...] = (
    (255, 90, 70), (255, 150, 40), (200, 90, 255), (240, 70, 160),
)
DRONE_SCARED: Color = (150, 160, 175)
DRONE_SCARED_FLASH: Color = (245, 245, 245)


class Fonts:
    """The fonts used by the UI, created once pygame is initialised."""

    def __init__(self) -> None:
        self.title = pygame.font.Font(None, 96)
        self.large = pygame.font.Font(None, 56)
        self.medium = pygame.font.Font(None, 36)
        self.small = pygame.font.Font(None, 26)


def draw_text(surface: pygame.Surface, font: pygame.font.Font, text: str,
              color: Color, pos: tuple[int, int],
              anchor: str = "center") -> pygame.Rect:
    """Draw one line of text.

    Args:
        surface: Where to draw.
        font: Font to use.
        text: The text.
        color: Text colour.
        pos: Anchor position in pixels.
        anchor: Which point of the text sits on ``pos``, as a
            ``pygame.Rect`` attribute name such as ``center`` or
            ``topleft``.

    Returns:
        The area covered by the text.
    """
    image = font.render(text, True, color)
    rect = image.get_rect(**{anchor: pos})
    surface.blit(image, rect)
    return rect
