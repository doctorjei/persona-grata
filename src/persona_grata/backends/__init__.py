"""Bundled secret backend registry.

Each bundled backend lives in its own module and owns everything backend-specific:
probe/prerequisite metadata, store-readiness detection, native metadata checks, guided
setup, and (later) invocation guards. Generic code iterates this registry instead of
branching on backend names.

Custom (non-bundled) backends are plain command pairs from the store data and are not
represented here; see schema validation and the installation flow.
"""

from __future__ import annotations

from . import gopass, pass_bash as pass_backend, plaintext, prs

# Installed-backend detection preference: deliberate installs over distro defaults.
BUNDLED_ORDER = ("prs", "gopass", "pass")

# Backend values accepted on the command line and shown in help.
PUBLISHED_BACKENDS = ("pass", "gopass", "prs", "text")

_MODULES = {module.NAME: module for module in (pass_backend, gopass, prs, plaintext)}
_ALIASES = {"text": plaintext}


def get(name):
    """Return the backend module for a name/alias, or None for custom backends."""
    if not isinstance(name, str):
        return None
    module = _MODULES.get(name)
    if module is not None:
        return module
    return _ALIASES.get(name)


def is_bundled(name):
    module = get(name)
    return module is not None and module.BUNDLED
