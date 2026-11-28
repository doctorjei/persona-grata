"""prs backend: native-store metadata checks and guided setup."""

from __future__ import annotations

import os
from pathlib import Path
import shlex
import stat

from . import common


NAME = "prs"
SELECTION = "prs"
EXECUTABLE = "prs"
REQUIRED = ("gpg",)
BUNDLED = True
NATIVE = True
PLAINTEXT = False
GUARDED = True
GUARD_FILES = True


def native_args(argv, entry, action):
    return common.native_args(argv, NAME, entry, action)


def guard_prefix(guard_dir):
    """Shell environment prefix that makes a launch fetch fail fast, never prompt."""
    return "PATH=" + shlex.quote(str(guard_dir)) + ':"$PATH"'


def check_store(manager, entry, writing):
    root = Path(os.environ.get("PASSWORD_STORE_DIR") or Path.home() / ".password-store").expanduser()
    common.check_directory(root)
    suffix, metadata = ".gpg", ".gpg-id"
    if writing and entry.endswith(suffix):
        return None  # prs show and add normalize an explicit .gpg suffix differently.
    destination = root / (entry + suffix)
    info = common.stat_path(destination)
    # prs also accepts an exact existing file without appending .gpg.
    if info is None:
        alternative = root / entry
        if common.stat_path(alternative) is not None:
            destination, info = alternative, common.stat_path(alternative)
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
    recipient_dir = root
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
    return common.listing_missing(EXECUTABLE, "list", NAME)


def setup(ctx):
    ctx.run_manager(["prs", "init"], "prs init")
    print("The 'prs' utility requires a key.\n\n[f]ile Path\n[i]nput stream (type it in)\n[C]reate a new key")
    choice = ctx.ask("Where should the key come from [f/i/C]?").lower()
    if choice in ("f", "i"):
        ctx.run_manager(["prs", "recipients", "add", "--secret"], "adding the key")
    elif choice == "c":
        ctx.run_manager(["prs", "recipients", "generate"], "generating a key")
    else:
        common.fail("Answer 'f', 'i' or 'C'.")
    print(" - Password store initialized.")
