"""Expected interaction: both a foreground terminal and a display capability."""

import pytest

from persona_grata import interaction


@pytest.fixture(autouse=True)
def reset_expectation():
    interaction.set_expected(True)
    yield
    interaction.set_expected(True)


def _foreground_terminal(monkeypatch, *, foreground=True):
    descriptors = []
    monkeypatch.setattr(interaction.os, "open", lambda *a, **k: descriptors.append(a) or 42)
    monkeypatch.setattr(interaction.os, "close", lambda descriptor: None)
    monkeypatch.setattr(interaction.os, "getpgrp", lambda: 7)
    monkeypatch.setattr(interaction.os, "tcgetpgrp", lambda descriptor: 7 if foreground else 9)
    return descriptors


def _no_terminal(monkeypatch):
    def denied(*args, **kwargs):
        raise OSError("no controlling terminal")

    monkeypatch.setattr(interaction.os, "open", denied)


def test_foreground_terminal_is_expected_interaction(monkeypatch):
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    descriptors = _foreground_terminal(monkeypatch)
    assert interaction.possible() is True
    assert interaction.expected() is True
    assert interaction.timeout_for(120) is None
    assert descriptors


def test_background_terminal_is_not_expected_and_stays_bounded(monkeypatch):
    monkeypatch.setenv("DISPLAY", ":99")
    _foreground_terminal(monkeypatch, foreground=False)
    assert interaction.expected() is False
    assert interaction.timeout_for(120) == 120


def test_display_without_terminal_is_capable_but_not_expected(monkeypatch):
    monkeypatch.setenv("DISPLAY", ":0")
    _no_terminal(monkeypatch)
    assert interaction.possible() is True
    assert interaction.expected() is False
    assert interaction.timeout_for(120) == 120


def test_wayland_display_counts_as_capability(monkeypatch):
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    _no_terminal(monkeypatch)
    assert interaction.possible() is True
    assert interaction.timeout_for(120) == 120


def test_opted_out_invocation_stays_bounded_even_in_the_foreground(monkeypatch):
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    _foreground_terminal(monkeypatch)
    interaction.set_expected(False)
    assert interaction.expected() is False
    assert interaction.timeout_for(120) == 120


def test_nothing_available_keeps_the_bound(monkeypatch):
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    _no_terminal(monkeypatch)
    assert interaction.possible() is False
    assert interaction.expected() is False
    assert interaction.timeout_for(120) == 120
