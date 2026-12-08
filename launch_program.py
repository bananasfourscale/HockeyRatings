"""launch_program

Thin entry point for the whole application. Its only job is to make the
repository root importable and then hand control to the user interface, which
builds the main window and runs the Tk loop.

Run from the repository root:

    python launch_program.py

Every module inside the package uses absolute imports rooted at
``Ranking_Engine`` (e.g. ``from Ranking_Engine.Configuration.weights import
team_weights``). This file is the single place that puts the repository root
on ``sys.path`` so those absolute imports resolve no matter where the process
is started from.
"""

import os
import sys

# Ensure the repository root (the directory that holds this file) is importable
# so that the ``Ranking_Engine`` package and its absolute imports resolve.
_repository_root = os.path.dirname(os.path.abspath(__file__))
if _repository_root not in sys.path:
    sys.path.insert(0, _repository_root)


def launch_program() -> None:
    """Start the application GUI and run its main loop."""
    # Import here (not at module top) so the sys.path fix above is guaranteed
    # to be in place before any Ranking_Engine import is attempted.
    from Ranking_Engine.User_Interface.main_engine import run_main_program
    run_main_program()


if __name__ == "__main__":
    launch_program()
