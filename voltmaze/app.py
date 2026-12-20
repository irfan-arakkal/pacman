"""The pygame window and main loop."""

from __future__ import annotations

import logging

import pygame

from voltmaze import theme
from voltmaze.config import GameConfig
from voltmaze.highscores import HighScoreTable
from voltmaze.screens import MainMenuScreen, Screen, new_game_screen

logger = logging.getLogger(__name__)

FPS = 60
MAX_FRAME_TIME = 0.05


class App:
    """Owns the window and runs the current screen every frame.

    Args:
        config: Validated game settings.
    """

    def __init__(self, config: GameConfig) -> None:
        self.config = config
        self.highscores = HighScoreTable(config.highscore_path)
        self.highscores.load()
        pygame.init()
        pygame.display.set_caption(theme.TITLE)
        self.surface = pygame.display.set_mode(theme.WINDOW_SIZE)
        self.fonts = theme.Fonts()
        self.running = True
        self.screen: Screen = MainMenuScreen(self)

    def switch(self, screen: Screen) -> None:
        """Show another screen from the next frame on."""
        self.screen = screen

    def start_game(self) -> None:
        """Begin a new game from level 1."""
        self.switch(new_game_screen(self))

    def save_score(self, name: str, score: int) -> None:
        """Add a score to the table and write it to disk."""
        rank = self.highscores.add(name, score)
        if rank is not None:
            logger.info("New highscore: rank %d", rank)
        self.highscores.save()

    def quit(self) -> None:
        """Stop the main loop."""
        self.running = False

    def run(self) -> None:
        """Run frames until the player quits, then close the window."""
        clock = pygame.time.Clock()
        try:
            while self.running:
                # Cap the time step so a stalled frame cannot make
                # characters jump through walls or drones.
                dt = min(clock.tick(FPS) / 1000.0, MAX_FRAME_TIME)
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.quit()
                    else:
                        self.screen.handle_event(event)
                self.screen.update(dt)
                self.surface.fill(theme.BACKGROUND)
                self.screen.draw(self.surface)
                pygame.display.flip()
        finally:
            pygame.quit()
