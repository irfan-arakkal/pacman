"""The screens of the game: menus, gameplay, pause and end of game.

Each screen receives pygame events, updates itself, draws itself, and
asks the :class:`~voltmaze.app.App` to switch to another screen when
needed.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from voltmaze import theme
from voltmaze.entities import Direction
from voltmaze.highscores import MAX_NAME_LENGTH, is_valid_name_char
from voltmaze.maze import MazeError
from voltmaze.render import LevelRenderer, draw_hud
from voltmaze.session import GameSession, Phase

if TYPE_CHECKING:
    from voltmaze.app import App

MOVE_KEYS: dict[int, Direction] = {
    pygame.K_UP: Direction.UP, pygame.K_w: Direction.UP,
    pygame.K_z: Direction.UP,
    pygame.K_DOWN: Direction.DOWN, pygame.K_s: Direction.DOWN,
    pygame.K_LEFT: Direction.LEFT, pygame.K_a: Direction.LEFT,
    pygame.K_q: Direction.LEFT,
    pygame.K_RIGHT: Direction.RIGHT, pygame.K_d: Direction.RIGHT,
}

CONFIRM_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)

INSTRUCTIONS = [
    "Guide the maintenance robot through the circuit maze.",
    "Collect every energy cell to clear the level, before time runs out.",
    "Power cores in the corners make the drones edible for a few seconds.",
    "Touching a drone costs a life; running out of time costs a life too.",
    "",
    "Move: arrow keys, WASD or ZQSD      Pause: P or Esc",
    "",
    "Cheats (for testing):",
    "F1 invincible   F2 skip level   F3 freeze drones",
    "F4 extra life   F5 speed boost   F6 scare drones",
    "(the number keys 1 to 6 work too)",
]


class Screen:
    """Base class for screens.

    Args:
        app: The application, used to switch screens and reach shared
            resources such as fonts and highscores.
    """

    def __init__(self, app: App) -> None:
        self.app = app

    def handle_event(self, event: pygame.event.Event) -> None:
        """React to one pygame event."""

    def update(self, dt: float) -> None:
        """Advance animations or game logic by ``dt`` seconds."""

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the screen."""


class Menu:
    """A vertical list of options chosen with the arrows and Enter.

    Args:
        options: Labels shown, top to bottom.
    """

    def __init__(self, options: list[str]) -> None:
        self.options = options
        self.selected = 0

    def handle_event(self, event: pygame.event.Event) -> str | None:
        """Move the selection, and return the label chosen with Enter."""
        if event.type != pygame.KEYDOWN:
            return None
        if event.key in (pygame.K_UP, pygame.K_w, pygame.K_z):
            self.selected = (self.selected - 1) % len(self.options)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.selected = (self.selected + 1) % len(self.options)
        elif event.key in CONFIRM_KEYS:
            return self.options[self.selected]
        return None

    def draw(self, surface: pygame.Surface, font: pygame.font.Font,
             top: int) -> None:
        """Draw the options centred horizontally, starting at ``top``."""
        x = surface.get_width() // 2
        for index, label in enumerate(self.options):
            chosen = index == self.selected
            text = f"> {label} <" if chosen else label
            color = theme.ACCENT if chosen else theme.TEXT_DIM
            theme.draw_text(surface, font, text, color, (x, top + index * 50))


class MainMenuScreen(Screen):
    """Title screen with the main menu and the best scores."""

    START, SCORES, HELP, EXIT = ("Start Game", "View Highscores",
                                 "Instructions", "Exit")

    def __init__(self, app: App) -> None:
        super().__init__(app)
        self.menu = Menu([self.START, self.SCORES, self.HELP, self.EXIT])

    def handle_event(self, event: pygame.event.Event) -> None:
        """Run the chosen menu entry."""
        choice = self.menu.handle_event(event)
        if choice == self.START:
            self.app.start_game()
        elif choice == self.SCORES:
            self.app.switch(HighscoresScreen(self.app))
        elif choice == self.HELP:
            self.app.switch(InstructionsScreen(self.app))
        elif choice == self.EXIT or (event.type == pygame.KEYDOWN
                                     and event.key == pygame.K_ESCAPE):
            self.app.quit()

    def draw(self, surface: pygame.Surface) -> None:
        """Draw title, menu and the top three scores."""
        fonts = self.app.fonts
        width = surface.get_width()
        theme.draw_text(surface, fonts.title, theme.TITLE.upper(),
                        theme.ACCENT, (width // 2, 140))
        theme.draw_text(surface, fonts.small,
                        "keep the grid running - dodge the drones",
                        theme.TEXT_DIM, (width // 2, 200))
        self.menu.draw(surface, fonts.medium, 300)
        theme.draw_text(surface, fonts.small, "BEST SCORES", theme.GOLD,
                        (width // 2, 540))
        best = self.app.highscores.entries[:3]
        if not best:
            theme.draw_text(surface, fonts.small, "no scores yet",
                            theme.TEXT_DIM, (width // 2, 575))
        for rank, entry in enumerate(best):
            theme.draw_text(surface, fonts.small,
                            f"{rank + 1}. {entry.name:<10} {entry.score:>7}",
                            theme.TEXT, (width // 2, 575 + rank * 28))


class HighscoresScreen(Screen):
    """The full top-10 table."""

    def handle_event(self, event: pygame.event.Event) -> None:
        """Go back to the main menu on any confirm or Esc key."""
        if event.type == pygame.KEYDOWN and (
                event.key in CONFIRM_KEYS or event.key == pygame.K_ESCAPE):
            self.app.switch(MainMenuScreen(self.app))

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the table."""
        fonts = self.app.fonts
        width = surface.get_width()
        theme.draw_text(surface, fonts.large, "HIGHSCORES", theme.GOLD,
                        (width // 2, 90))
        entries = self.app.highscores.entries
        if not entries:
            theme.draw_text(surface, fonts.medium, "No scores yet.",
                            theme.TEXT_DIM, (width // 2, 300))
        for rank, entry in enumerate(entries, start=1):
            y = 160 + rank * 40
            theme.draw_text(surface, fonts.medium, f"{rank:>2}.", theme.TEXT,
                            (width // 2 - 160, y), "midright")
            theme.draw_text(surface, fonts.medium, entry.name, theme.TEXT,
                            (width // 2 - 140, y), "midleft")
            theme.draw_text(surface, fonts.medium, str(entry.score),
                            theme.ACCENT, (width // 2 + 200, y), "midright")
        theme.draw_text(surface, fonts.small, "Enter or Esc: back",
                        theme.TEXT_DIM, (width // 2, 660))


class InstructionsScreen(Screen):
    """Controls and rules."""

    def handle_event(self, event: pygame.event.Event) -> None:
        """Go back to the main menu on any confirm or Esc key."""
        if event.type == pygame.KEYDOWN and (
                event.key in CONFIRM_KEYS or event.key == pygame.K_ESCAPE):
            self.app.switch(MainMenuScreen(self.app))

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the instructions text."""
        fonts = self.app.fonts
        width = surface.get_width()
        theme.draw_text(surface, fonts.large, "HOW TO PLAY", theme.ACCENT,
                        (width // 2, 80))
        for index, line in enumerate(INSTRUCTIONS):
            theme.draw_text(surface, fonts.small, line, theme.TEXT,
                            (width // 2, 160 + index * 34))
        theme.draw_text(surface, fonts.small, "Enter or Esc: back",
                        theme.TEXT_DIM, (width // 2, 660))


class MessageScreen(Screen):
    """A short message, for example an error, then the main menu."""

    def __init__(self, app: App, title: str, message: str) -> None:
        super().__init__(app)
        self.title = title
        self.message = message

    def handle_event(self, event: pygame.event.Event) -> None:
        """Go back to the main menu on any key."""
        if event.type == pygame.KEYDOWN:
            self.app.switch(MainMenuScreen(self.app))

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the message."""
        fonts = self.app.fonts
        width = surface.get_width()
        theme.draw_text(surface, fonts.large, self.title, theme.WARNING,
                        (width // 2, 280))
        theme.draw_text(surface, fonts.small, self.message, theme.TEXT,
                        (width // 2, 350))
        theme.draw_text(surface, fonts.small, "press any key",
                        theme.TEXT_DIM, (width // 2, 420))


class GameScreen(Screen):
    """Gameplay, with the HUD and the pause menu.

    Args:
        app: The application.
        session: A new game session.
    """

    RESUME, QUIT = "Resume", "Main Menu"

    CHEAT_KEYS = {
        pygame.K_F1: "invincible", pygame.K_1: "invincible",
        pygame.K_F2: "skip", pygame.K_2: "skip",
        pygame.K_F3: "frozen", pygame.K_3: "frozen",
        pygame.K_F4: "life", pygame.K_4: "life",
        pygame.K_F5: "boost", pygame.K_5: "boost",
        pygame.K_F6: "scare", pygame.K_6: "scare",
    }

    def __init__(self, app: App, session: GameSession) -> None:
        super().__init__(app)
        self.session = session
        self.paused = False
        self.pause_menu = Menu([self.RESUME, self.QUIT])
        self.clock = 0.0
        self.area = pygame.Rect(
            16, theme.HUD_HEIGHT + 26, theme.WINDOW_SIZE[0] - 32,
            theme.WINDOW_SIZE[1] - theme.HUD_HEIGHT - 60)
        self.renderer = LevelRenderer(session.maze, self.area)

    def _use_cheat(self, cheat: str) -> None:
        """Apply a cheat chosen from the keyboard."""
        session = self.session
        if cheat in ("invincible", "frozen", "boost"):
            session.toggle_cheat(cheat)
        elif cheat == "skip":
            session.cheat_skip_level()
        elif cheat == "life":
            session.cheat_extra_life()
        elif cheat == "scare":
            session.cheat_frighten()

    def handle_event(self, event: pygame.event.Event) -> None:
        """Steer, pause, or use cheats."""
        if event.type == pygame.WINDOWFOCUSLOST:
            self.paused = True
            return
        if self.paused:
            choice = self.pause_menu.handle_event(event)
            if choice == self.RESUME or (
                    event.type == pygame.KEYDOWN
                    and event.key in (pygame.K_p, pygame.K_ESCAPE)):
                self.paused = False
            elif choice == self.QUIT:
                self.app.switch(MainMenuScreen(self.app))
            return
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_p, pygame.K_ESCAPE):
            self.paused = True
            self.pause_menu.selected = 0
        elif event.key in MOVE_KEYS:
            self.session.steer(MOVE_KEYS[event.key])
        elif event.key in self.CHEAT_KEYS:
            self._use_cheat(self.CHEAT_KEYS[event.key])

    def update(self, dt: float) -> None:
        """Run the game rules unless paused, and react to level changes."""
        if self.paused:
            return
        self.clock += dt
        level_before = self.session.level_index
        try:
            self.session.update(dt)
        except MazeError as exc:
            self.app.switch(EndScreen(self.app, self.session.score, False,
                                      f"Level could not be built: {exc}"))
            return
        if self.session.level_index != level_before:
            self.renderer = LevelRenderer(self.session.maze, self.area)
        if self.session.is_over:
            self.app.switch(EndScreen(self.app, self.session.score,
                                      self.session.phase == Phase.WON))

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the level, the HUD and any overlay."""
        fonts = self.app.fonts
        self.renderer.draw(surface, self.session, self.clock)
        draw_hud(surface, fonts, self.session)
        width, height = surface.get_size()
        theme.draw_text(surface, fonts.small, "P / Esc: pause",
                        theme.TEXT_DIM, (width // 2, height - 16))
        phase = self.session.phase
        if phase == Phase.READY:
            theme.draw_text(surface, fonts.large, "READY", theme.GOLD,
                            (width // 2, height // 2))
        elif phase == Phase.LEVEL_CLEAR:
            theme.draw_text(surface, fonts.large, "LEVEL CLEAR",
                            theme.ACCENT, (width // 2, height // 2))
        if self.paused:
            shade = pygame.Surface((width, height), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 170))
            surface.blit(shade, (0, 0))
            theme.draw_text(surface, fonts.large, "PAUSED", theme.TEXT,
                            (width // 2, height // 2 - 90))
            self.pause_menu.draw(surface, fonts.medium, height // 2 - 10)


class EndScreen(Screen):
    """Victory or game over: shows the score and asks for a name.

    Args:
        app: The application.
        score: Final score.
        won: True for a victory, False for a game over.
        note: Optional extra line, for example an error explanation.
    """

    def __init__(self, app: App, score: int, won: bool,
                 note: str = "") -> None:
        super().__init__(app)
        self.score = score
        self.won = won
        self.note = note
        self.name = ""
        self.blink = 0.0

    def handle_event(self, event: pygame.event.Event) -> None:
        """Edit the name; Enter saves it, Esc skips saving."""
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.app.save_score(self.name, self.score)
            self.app.switch(MainMenuScreen(self.app))
        elif event.key == pygame.K_ESCAPE:
            self.app.switch(MainMenuScreen(self.app))
        elif event.key == pygame.K_BACKSPACE:
            self.name = self.name[:-1]
        elif (len(self.name) < MAX_NAME_LENGTH
              and is_valid_name_char(event.unicode)
              and not (event.unicode == " " and not self.name)):
            self.name += event.unicode

    def update(self, dt: float) -> None:
        """Animate the text cursor."""
        self.blink += dt

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the result, the score and the name field."""
        fonts = self.app.fonts
        width = surface.get_width()
        if self.won:
            theme.draw_text(surface, fonts.title, "VICTORY!", theme.GOLD,
                            (width // 2, 150))
            theme.draw_text(surface, fonts.medium,
                            "Congratulations, the whole grid is powered "
                            "up!", theme.TEXT, (width // 2, 220))
        else:
            theme.draw_text(surface, fonts.title, "GAME OVER",
                            theme.WARNING, (width // 2, 150))
        if self.note:
            theme.draw_text(surface, fonts.small, self.note, theme.TEXT_DIM,
                            (width // 2, 260))
        theme.draw_text(surface, fonts.large, f"FINAL SCORE {self.score}",
                        theme.ACCENT, (width // 2, 330))
        theme.draw_text(surface, fonts.medium,
                        "Enter your name (letters, digits, spaces):",
                        theme.TEXT, (width // 2, 420))
        cursor = "_" if int(self.blink * 2) % 2 == 0 else " "
        box = pygame.Rect(0, 0, 360, 56)
        box.center = (width // 2, 480)
        pygame.draw.rect(surface, theme.WALL_EDGE, box, 2, border_radius=6)
        theme.draw_text(surface, fonts.large, self.name + cursor, theme.TEXT,
                        box.center)
        theme.draw_text(surface, fonts.small,
                        "Enter: save score    Esc: skip", theme.TEXT_DIM,
                        (width // 2, 560))


def new_game_screen(app: App) -> Screen:
    """Start a new game, or explain why it could not start."""
    try:
        session = GameSession(app.config)
    except MazeError as exc:
        return MessageScreen(app, "CANNOT START", str(exc))
    return GameScreen(app, session)
