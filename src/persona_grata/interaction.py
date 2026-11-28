"""Detection of expected user interaction: foreground terminal plus a display.

Persona-grata bounds an operation only when user interaction is not expected.
Dropping a bound requires both:

1. we expect the user to be interacting directly (this invocation is not a
   background job or an automated operation; ``-n/--no-tty`` marks the latter), and
2. the user actually can interact: a controlling terminal or a display (so a
   graphical pinentry popup counts).
"""

from __future__ import annotations

import os


_EXPECTED = True


def set_expected(value):
    """Record whether this invocation expects direct user interaction."""
    global _EXPECTED
    _EXPECTED = bool(value)


def _foreground_terminal():
    """True when a controlling terminal exists and we are its foreground group."""
    try:
        descriptor = os.open("/dev/tty", os.O_RDWR | os.O_NOCTTY | os.O_CLOEXEC)
    except OSError:
        return False
    try:
        try:
            return os.getpgrp() == os.tcgetpgrp(descriptor)
        except OSError:
            return True  # Cannot tell: a terminal exists, so stay permissive.
    finally:
        os.close(descriptor)


def possible():
    """True when the user could be shown something: terminal or GUI display."""
    return (_foreground_terminal()
            or bool(os.environ.get("DISPLAY"))
            or bool(os.environ.get("WAYLAND_DISPLAY")))


def expected():
    """True when we expect the user to answer: opted in and in the foreground."""
    return _EXPECTED and _foreground_terminal()


def timeout_for(seconds):
    """Subprocess bound to use: None (no bound) only under expected interaction."""
    return None if expected() and possible() else seconds
