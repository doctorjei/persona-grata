"""Plaintext backend descriptor: command-based, never detected or initialized by PG."""

from __future__ import annotations


NAME = "plaintext"
SELECTION = "text"
EXECUTABLE = None
REQUIRED = ()
BUNDLED = False
NATIVE = False
PLAINTEXT = True


def native_args(argv, entry, action):
    return False
