"""Shared, read-only metadata helpers for bundled secret backend checks.

No manager or crypto commands are run here: even gopass ls can create directories.
Unknown command/configuration variants return None so callers fetch strictly.
"""

from __future__ import annotations

import os
from pathlib import Path
import stat
import subprocess

from ..interaction import timeout_for


SECRET_TIMEOUT = 120

_LIMIT = 64 * 1024


def fail(message):
    raise ValueError(message)


def stat_path(path):
    try:
        return path.stat()
    except FileNotFoundError:
        # A dangling entry link is not an absent credential to replace/prompt for.
        try:
            return path.lstat() if path.is_symlink() else None
        except OSError:
            fail("Cannot access secret store metadata or destination.")
    except OSError:
        fail("Cannot access secret store metadata or destination.")


def read_text(path):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                fail("Secret store metadata must be a regular file.")
            body = stream.read(_LIMIT + 1)
    except OSError:
        fail("Cannot read secret store metadata.")
    if len(body) > _LIMIT:
        fail("Secret store metadata is too large.")
    try:
        return body.decode("utf-8")
    except UnicodeError:
        fail("Secret store metadata is not UTF-8 text.")


def check_directory(path, *, writing=False):
    info = stat_path(path)
    if info is None:
        fail("Secret store is missing or uninitialized; initialize it explicitly first.")
    if not stat.S_ISDIR(info.st_mode) or not os.access(path, os.R_OK | os.X_OK):
        fail("Secret store or destination directory is inaccessible.")
    if writing and not os.access(path, os.W_OK | os.X_OK):
        fail("Secret store destination is not writable.")


def native_args(argv, name, entry, action):
    """Only inspect metadata for understood native invocations, never arbitrary wrappers."""
    if Path(argv[0]).name != name or argv[-1] != entry:
        return False
    verb = "show" if action == "fetch" else ("add" if name == "prs" else "insert")
    allowed = {"--", "-o", "--password", "--first", "--no-interact", "-I", "--quiet", "-q",
               "-m", "--multiline", "-f", "--force", "--stdin", "-S", "--nofuzzysearch", "--nosync"}
    return len(argv) >= 3 and argv[1] == verb and all(arg in allowed for arg in argv[2:-1])


def listing_missing(executable, verb, name):
    """True when the manager's store listing fails, i.e. the store looks missing."""
    try:
        proc = subprocess.run([executable, verb], stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=timeout_for(SECRET_TIMEOUT))
    except (OSError, subprocess.TimeoutExpired):
        fail(f"Could not check the '{name}' password store (prime gpg-agent if needed).")
    return proc.returncode != 0
