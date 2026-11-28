"""Plaintext backend descriptor: command-based, never detected or initialized by PG."""

from __future__ import annotations


NAME = "plaintext"
SELECTION = "text"
EXECUTABLE = None
REQUIRED = ()
BUNDLED = False
NATIVE = False
PLAINTEXT = True
GUARDED = False
GUARD_FILES = False


def native_args(argv, entry, action):
    return False


def guard_prefix(guard_dir):
    return ""
