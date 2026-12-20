"""Draw a game session: maze, pickups, characters and HUD."""

from __future__ import annotations

import math

import pygame

from voltmaze import theme
from voltmaze.entities import Direction
from voltmaze.maze import DIRECTIONS, Maze
from voltmaze.session import GameSession, Phase

FLASH_WARNING_TIME = 2.0


class LevelRenderer:
    """Draws one level, scaled to fit a screen area.

    The walls never change during a level, so they are drawn once onto
    a background surface that is copied every frame.

    Args:
        maze: The level's maze.
        area: Screen area available for the maze.
    """

    def __init__(self, maze: Maze, area: pygame.Rect) -> None:
        self.maze = maze
        self.tile = max(4, min(area.width // maze.width,
                               area.height // maze.height))
        self.origin = (area.x + (area.width - self.tile * maze.width) // 2,
                       area.y + (area.height - self.tile * maze.height) // 2)
        self.background = self._draw_walls()

    def _draw_walls(self) -> pygame.Surface:
        """Draw the maze walls with a bright edge facing the corridors."""
        size = self.tile
        surface = pygame.Surface((size * self.maze.width,
                                  size * self.maze.height))
        surface.fill(theme.FLOOR)
        edge = max(1, size // 8)
        for y in range(self.maze.height):
            for x in range(self.maze.width):
                if not self.maze.walls[y][x]:
                    continue
                rect = pygame.Rect(x * size, y * size, size, size)
                pygame.draw.rect(surface, theme.WALL_FILL, rect)
                for dx, dy in DIRECTIONS:
                    if self.maze.is_wall((x + dx, y + dy)):
                        continue
                    if dx:
                        left = rect.right - edge if dx > 0 else rect.left
                        pygame.draw.rect(surface, theme.WALL_EDGE,
                                         (left, rect.top, edge, size))
                    else:
                        top = rect.bottom - edge if dy > 0 else rect.top
                        pygame.draw.rect(surface, theme.WALL_EDGE,
                                         (rect.left, top, size, edge))
        return surface

    def to_pixels(self, pos: tuple[float, float]) -> tuple[int, int]:
        """Convert a position in tiles to the pixel at its centre."""
        half = self.tile / 2
        return (int(self.origin[0] + pos[0] * self.tile + half),
                int(self.origin[1] + pos[1] * self.tile + half))

    def draw(self, surface: pygame.Surface, session: GameSession,
             clock: float) -> None:
        """Draw the whole level.

        Args:
            surface: Where to draw.
            session: The game to show.
            clock: Seconds since the game started, for animations.
        """
        surface.blit(self.background, self.origin)
        self._draw_pickups(surface, session, clock)
        for index, drone in enumerate(session.drones):
            if drone.active:
                self._draw_drone(surface, session, index, clock)
        if session.phase != Phase.LOST:
            self._draw_robot(surface, session)

    def _draw_pickups(self, surface: pygame.Surface, session: GameSession,
                      clock: float) -> None:
        """Draw energy cells as small squares and cores as pulsing rings."""
        cell = max(2, self.tile // 5)
        for tile in session.cells:
            cx, cy = self.to_pixels(tile)
            pygame.draw.rect(surface, theme.CELL,
                             (cx - cell // 2, cy - cell // 2, cell, cell))
        pulse = 0.75 + 0.25 * math.sin(clock * 6)
        radius = max(3, int(self.tile * 0.33 * pulse))
        for tile in session.cores:
            centre = self.to_pixels(tile)
            pygame.draw.circle(surface, theme.CORE_GLOW, centre, radius, 2)
            pygame.draw.circle(surface, theme.CORE, centre,
                               max(2, radius // 2))

    def _draw_robot(self, surface: pygame.Surface,
                    session: GameSession) -> None:
        """Draw the player's robot: a rounded box with a visor."""
        player = session.player
        cx, cy = self.to_pixels(player.position)
        size = max(4, int(self.tile * 0.78))
        body = pygame.Rect(0, 0, size, size)
        body.center = (cx, cy)
        pygame.draw.rect(surface, theme.ROBOT_BODY, body,
                         border_radius=max(1, size // 4))
        dx, dy = player.facing.value
        visor = pygame.Rect(0, 0, size // 2 if dy == 0 else size // 3,
                            size // 3 if dy == 0 else size // 2)
        visor.center = (cx + dx * size // 5, cy + dy * size // 5)
        pygame.draw.rect(surface, theme.ROBOT_DARK, visor,
                         border_radius=max(1, size // 10))
        if session.cheats.invincible:
            pygame.draw.rect(surface, theme.GOLD, body.inflate(4, 4), 2,
                             border_radius=max(1, size // 4))

    def _draw_drone(self, surface: pygame.Surface, session: GameSession,
                    index: int, clock: float) -> None:
        """Draw a drone: a diamond hull with one eye looking ahead."""
        drone = session.drones[index]
        cx, cy = self.to_pixels(drone.position)
        half = max(3, int(self.tile * 0.42))
        if drone.frightened:
            flashing = (session.frightened_left < FLASH_WARNING_TIME
                        and int(clock * 8) % 2 == 0)
            color = theme.DRONE_SCARED_FLASH if flashing \
                else theme.DRONE_SCARED
        else:
            color = theme.DRONE_COLORS[index % len(theme.DRONE_COLORS)]
        hull = [(cx, cy - half), (cx + half, cy), (cx, cy + half),
                (cx - half, cy)]
        pygame.draw.polygon(surface, color, hull)
        eye = max(2, half // 2)
        pygame.draw.circle(surface, theme.BACKGROUND, (cx, cy), eye)
        if not drone.frightened:
            dx, dy = (drone.direction or Direction.DOWN).value
            pupil = max(1, eye // 2)
            pygame.draw.circle(surface, theme.TEXT,
                               (cx + dx * pupil, cy + dy * pupil), pupil)


def draw_hud(surface: pygame.Surface, fonts: theme.Fonts,
             session: GameSession) -> None:
    """Draw score, lives, level, time and active cheats at the top."""
    width = surface.get_width()
    pygame.draw.rect(surface, theme.BACKGROUND,
                     (0, 0, width, theme.HUD_HEIGHT))
    pygame.draw.line(surface, theme.WALL_FILL, (0, theme.HUD_HEIGHT - 1),
                     (width, theme.HUD_HEIGHT - 1), 2)
    middle = theme.HUD_HEIGHT // 2
    theme.draw_text(surface, fonts.medium, f"SCORE {session.score}",
                    theme.TEXT, (20, middle), "midleft")
    theme.draw_text(surface, fonts.medium,
                    f"LEVEL {session.level_index + 1}/{session.level_count}",
                    theme.TEXT, (width * 2 // 5, middle))
    time_color = theme.WARNING if session.seconds_left <= 10 else theme.TEXT
    theme.draw_text(surface, fonts.medium, f"TIME {session.seconds_left}",
                    time_color, (width * 3 // 5, middle))
    theme.draw_text(surface, fonts.medium, f"LIVES {session.lives}",
                    theme.TEXT, (width - 20, middle), "midright")
    labels = session.cheats.labels()
    if labels:
        theme.draw_text(surface, fonts.small, "CHEAT: " + " ".join(labels),
                        theme.GOLD, (width // 2, theme.HUD_HEIGHT + 12))
