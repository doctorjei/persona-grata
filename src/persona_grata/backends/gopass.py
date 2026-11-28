"""gopass backend: native-store metadata checks and guided setup.

Metadata checks never invoke gopass itself; the guided setup runs the manager's own
commands non-interactively using the answers collected here.
"""

from __future__ import annotations

import configparser
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import stat

from . import common


NAME = "gopass"
SELECTION = "gopass"
EXECUTABLE = "gopass"
REQUIRED = ()
BUNDLED = True
NATIVE = True
PLAINTEXT = False
GUARDED = True
GUARD_FILES = True


def native_args(argv, entry, action):
    return common.native_args(argv, NAME, entry, action)


def guard_prefix(guard_dir):
    """Shell environment prefix that makes a launch fetch fail fast, never prompt."""
    return "GOPASS_GPG_BINARY=" + shlex.quote(str(Path(guard_dir) / "gpg"))


def _parse_config(path):
    """Read the simple native git-style format; do not guess include/legacy semantics."""
    if common.stat_path(path) is None:
        return {}
    parser = configparser.RawConfigParser(strict=False, allow_no_value=True)
    try:
        parser.read_string(common.read_text(path))
    except configparser.Error:
        return None
    if parser.defaults():
        return None
    values = {}
    for section in parser.sections():
        if section.lower().startswith(("include", "default")):
            return None
        match = re.fullmatch(r'([^\s]+)(?: "([^"\\]+)")?', section)
        if not match:
            return None
        prefix = match[1].lower() + ("." + match[2] if match[2] else "")
        for key, value in parser.items(section):
            value = value or "true"
            if value.startswith('"'):
                try:
                    value = json.loads(value)
                except (ValueError, TypeError):
                    return None
            elif any(c in value for c in '#;"\\'):
                return None
            if not isinstance(value, str):
                return None
            values[prefix + "." + key] = value
    return values


def _resolve_store(entry):
    home = Path(os.environ.get("GOPASS_HOMEDIR") or Path.home())
    override = os.environ.get("GOPASS_HOMEDIR")
    config_home = home / ".config" if override else Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")
    data_home = home / ".local/share" if override else Path(os.environ.get("XDG_DATA_HOME") or home / ".local/share")
    paths = [] if os.environ.get("GOPASS_CONFIG_NOSYSTEM") else [Path("/etc/gopass/config")]
    paths.append(Path(os.environ.get("GOPASS_CONFIG") or config_home / "gopass/config").expanduser())
    values = {}
    for path in paths:
        parsed = _parse_config(path)
        if parsed is None:
            return None
        values.update(parsed)
    env_values = {}
    try:
        count = int(os.environ.get("GOPASS_CONFIG_COUNT", "0"))
        if not 0 <= count <= 1024:
            return None
        for index in range(count):
            env_values[os.environ[f"GOPASS_CONFIG_KEY_{index}"]] = os.environ[f"GOPASS_CONFIG_VALUE_{index}"]
    except (ValueError, KeyError):
        return None
    values.update(env_values)
    legacy = home / ".password-store"
    default = legacy if common.stat_path(legacy) is not None else data_home / "gopass/stores/root"
    root = os.environ.get("PASSWORD_STORE_DIR") or values.get("mounts.path") or default
    mounts = {key[len("mounts."):-len(".path")]: value for key, value in values.items()
              if key.startswith("mounts.") and key.endswith(".path") and key != "mounts.path"}
    # Root-local defaults are inherited by mounted stores; local mounts are not.
    for filename in ("config", "config.worktree"):
        parsed = _parse_config(Path(root).expanduser() / filename)
        if parsed is None or "mounts.path" in parsed:
            return None
        values.update(parsed)
    for alias in sorted(mounts, key=len, reverse=True):
        if entry == alias:
            return None  # A mount directory is not an exact credential entry.
        if entry.startswith(alias + "/"):
            # The native CLI requires its root store to be initialized as well.
            base = Path(root).expanduser()
            common.check_directory(base)
            if not any(common.stat_path(base / marker) is not None for marker in
                       (".age-recipients", ".gpg-id", ".plain-id")):
                common.fail("Secret root store is uninitialized.")
            root, entry = mounts[alias], entry[len(alias) + 1:]
            break
    root = Path(root).expanduser()
    for filename in ("config", "config.worktree"):
        parsed = _parse_config(root / filename)
        if parsed is None:
            return None
        # A local path override or non-filesystem backend needs native resolution.
        if "mounts.path" in parsed or parsed.get("storage.backend", "fs") not in ("fs", "gitfs", "jjfs", "fossilfs"):
            return None
        values.update(parsed)
    values.update(env_values)
    if values.get("storage.backend", "fs") not in ("fs", "gitfs", "jjfs", "fossilfs"):
        return None
    if any(values.get(key, "false").lower() in ("true", "yes", "on", "1")
           for key in ("core.casefold", "recipients.check")):
        return None  # Do not guess native casefold or recipient-hash semantics.
    return root, entry, values


def check_store(manager, entry, writing):
    resolved = _resolve_store(entry)
    if resolved is None:
        return None
    root, entry, values = resolved
    if writing and values.get("core.readonly", "false").lower() in ("true", "yes", "on", "1"):
        common.fail("Secret store is configured read-only.")
    common.check_directory(root)
    suffix, metadata = ".gpg", ".gpg-id"
    if common.stat_path(root / ".age-ids") is not None:
        return None  # Native detection may migrate this, even alongside .gpg-id.
    for marker, extension in ((".age-recipients", ".age"), (".gpg-id", ".gpg"), (".plain-id", ".txt")):
        if common.stat_path(root / marker) is not None:
            suffix, metadata = extension, marker
            break
    else:
        common.fail("Secret store is uninitialized; initialize it explicitly first.")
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
    recipient_dir = destination.parent
    while common.stat_path(recipient_dir / metadata) is None and recipient_dir != root:
        recipient_dir = recipient_dir.parent
    recipient_path = recipient_dir / metadata
    if common.stat_path(recipient_path) is None:
        common.fail("Secret store is uninitialized; no recipient metadata is available.")
    body = common.read_text(recipient_path)
    if metadata != ".plain-id" and not any(line.split("#", 1)[0].strip() for line in body.splitlines()):
        common.fail("Secret store recipient metadata is empty.")
    return None if uncertain_write else info is not None


def store_missing():
    return common.listing_missing(EXECUTABLE, "ls", NAME)


def setup(ctx):
    """Guided store initialization; mirrors the historic wizard exactly."""
    crypto = {}
    if shutil.which("gpg"):
        crypto["G"] = ("GPG-CLI", "gpgcli")
    if shutil.which("age"):
        crypto["a"] = ("age", "age")
    crypto["p"] = ("plaintext", "plain")
    if len(crypto) == 1:
        print("WARNING: only plaintext storage is available; install 'gpg' or 'age' for encryption.")
        chosen_crypto = "plain"
    else:
        print("Cryptographic backend options:\n" + "\n".join(
            f"[{letter}] {name}" for letter, (name, _) in crypto.items()))
        print("WARNING: storing passwords / keys / tokens in plaintext is INSECURE.")
        chosen_crypto = ctx.choose("Which backend should encrypt the store", crypto, next(iter(crypto)))
    storage = {"F": ("Filesystem", "fs")}
    if shutil.which("git"):
        storage["g"] = ("git", "gitfs")
    if len(storage) == 1:
        chosen_storage = "fs"
    else:
        print("Storage options:\n[F] Filesystem\n[g] git")
        chosen_storage = ctx.choose("Which backend should store the data", storage, "F")
    argv = ["gopass", "init", "--crypto", chosen_crypto, "--storage", chosen_storage]
    if chosen_crypto != "plain":
        argv.append(ctx.key_source("gopass"))
    ctx.run_manager(argv, "gopass init")
    print(" - Password store initialized.")
