"""pass backend: native-store metadata checks and guided setup."""

from __future__ import annotations

import os
from pathlib import Path
import stat

from . import common


NAME = "pass"
SELECTION = "pass"
EXECUTABLE = "pass"
REQUIRED = ("gpg",)
BUNDLED = True
NATIVE = True
PLAINTEXT = False
GUARDED = True
GUARD_FILES = False


def native_args(argv, entry, action):
    return common.native_args(argv, NAME, entry, action)


def guard_prefix(guard_dir):
    """Shell environment prefix that makes a launch fetch fail fast, never prompt."""
    return 'PASSWORD_STORE_GPG_OPTS="--pinentry-mode error ${PASSWORD_STORE_GPG_OPTS-}"'


def check_store(manager, entry, writing):
    root = Path(os.environ.get("PASSWORD_STORE_DIR") or Path.home() / ".password-store").expanduser()
    common.check_directory(root)
    suffix, metadata = ".gpg", ".gpg-id"
    destination = root / (entry + suffix)
    info = common.stat_path(destination)
    if info is not None and not (stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode)):
        common.fail("Secret credential destination is not a regular file.")
    parent = destination.parent
    while common.stat_path(parent) is None:
        parent = parent.parent
    common.check_directory(parent, writing=writing)
    # Some writers replace an entry atomically, others follow and overwrite it.
    # Do not turn uncertain file/link write semantics into a new link restriction.
    uncertain_write = writing and info is not None and (
        stat.S_ISLNK(info.st_mode) or not os.access(destination, os.W_OK))
    if os.environ.get("PASSWORD_STORE_KEY", "").strip():
        return None if uncertain_write else info is not None
    recipient_dir = destination.parent
    while common.stat_path(recipient_dir / metadata) is None and recipient_dir != root:
        recipient_dir = recipient_dir.parent
    recipient_path = recipient_dir / metadata
    if common.stat_path(recipient_path) is None:
        common.fail("Secret store is uninitialized; no recipient metadata is available.")
    body = common.read_text(recipient_path)
    if not any(line.split("#", 1)[0].strip() for line in body.splitlines()):
        common.fail("Secret store recipient metadata is empty.")
    return None if uncertain_write else info is not None


def store_missing():
    path = Path(os.environ.get("PASSWORD_STORE_DIR") or Path.home() / ".password-store")
    # Never reinitialize an existing pass directory: init rewrites .gpg-id.
    if path.exists():
        return False
    return common.listing_missing(EXECUTABLE, "ls", NAME)


def setup(ctx):
    key_id = ctx.key_source("pass")
    ctx.run_manager(["pass", "init", key_id], "pass init")
    print(" - Password store initialized.")
