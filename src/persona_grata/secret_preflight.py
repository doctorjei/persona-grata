"""Read-only native store metadata checks, not a guarantee of a future import.

No manager discovery commands are run: even gopass ls can create directories.
Unknown command/configuration variants return None so callers fetch strictly.
Backend-specific metadata semantics live in persona_grata.backends.
"""

from __future__ import annotations

from collections.abc import Mapping
import shlex
import shutil
import subprocess

from .backends import get as get_backend
from .backends.common import fail as _fail


_TIMEOUT = 120


def _entry(manager):
    entry = manager.get("entry")
    if (not isinstance(entry, str) or not entry or entry.startswith(("/", "-"))
            or any(c in entry for c in "\x00\r\n")
            or any(p in ("", ".", "..") for p in entry.split("/"))):
        _fail("Secret entry must be a nonempty store-relative path without traversal.")
    return entry


def _argv(manager, action, entry):
    command = manager.get(action)
    try:
        if isinstance(command, str):
            if command.endswith(entry) and command[:-len(entry)].endswith((" ", "\t")):
                argv = shlex.split(command[:-len(entry)]) + [entry]
            else:
                argv = shlex.split(command)
        elif isinstance(command, (list, tuple)):
            argv = list(command)
        else:
            argv = []
    except ValueError:
        _fail(f"Secret backend '{action}' command has invalid quoting.")
    if (not argv or any(not isinstance(arg, str) or "\x00" in arg for arg in argv)
            or not argv[0]):
        _fail(f"Secret backend has no valid '{action}' command.")
    return argv


def _hook(argv):
    try:
        proc = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=_TIMEOUT)
    except subprocess.TimeoutExpired:
        _fail("Secret backend readiness check timed out.")
    except OSError:
        _fail("Secret backend readiness check could not run.")
    if proc.returncode:
        _fail("Secret backend readiness check failed.")


def check_store(manager, *, writing=False) -> bool | None:
    """Return exact entry existence, or None when native metadata cannot determine it.

    True does not promise decryption: callers must fetch strictly and propagate
    read failures. Recipient metadata checks do not prove crypto/key readiness;
    the real import and readback must precede pg registration.
    """
    if not isinstance(manager, Mapping):
        _fail("Secret backend must be a mapping.")
    entry = _entry(manager)
    fetch = _argv(manager, "fetch", entry)
    store = _argv(manager, "store", entry) if writing else None
    probe = manager.get("probe") or fetch[0]
    if not isinstance(probe, str) or not probe or "\x00" in probe or shutil.which(probe) is None:
        _fail("Secret backend is not installed.")
    if shutil.which(fetch[0]) is None or (store and shutil.which(store[0]) is None):
        _fail("Secret backend command is not installed.")
    if manager.get("check") not in (None, ""):
        _hook(_argv(manager, "check", entry))
    backend = get_backend(manager.get("name"))
    if backend is None or not backend.NATIVE or not backend.native_args(fetch, entry, "fetch"):
        return None
    if store and not backend.native_args(store, entry, "store"):
        return None
    return backend.check_store(manager, entry, writing)
