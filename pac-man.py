"""Command-line entry point: ``python3 pac-man.py config.json``."""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

from voltmaze.config import ConfigError, load_config

USAGE = "usage: python3 pac-man.py <config.json>"


def main(argv: list[str]) -> int:
    """Check the arguments, load the configuration and run the game.

    Args:
        argv: The command line, program name included.

    Returns:
        The process exit status: 0 on success, 1 on error, 2 on misuse.
    """
    logging.basicConfig(level=logging.INFO,
                        format="[%(levelname)s] %(message)s")
    if len(argv) != 2:
        print(f"Error: expected exactly one argument.\n{USAGE}",
              file=sys.stderr)
        return 2
    try:
        config = load_config(Path(argv[1]))
    except ConfigError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    try:
        from voltmaze.app import App
    except ImportError as exc:
        print(f"Error: cannot load the game ({exc}). "
              "Run 'make install' first.", file=sys.stderr)
        return 1

    try:
        App(config).run()
    except KeyboardInterrupt:
        return 130
    except Exception as exc:  # last resort: never show a traceback
        print(f"Error: the game stopped unexpectedly: {exc}",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
