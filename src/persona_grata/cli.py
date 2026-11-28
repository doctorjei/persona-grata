"""Explicit agent lifecycle commands; configuration documents define variants."""

import argparse
import os
from pathlib import Path
import stat
import sys

from .backends import PUBLISHED_BACKENDS as _PUBLISHED_BACKENDS


_TOKEN_LIMIT = 65536
PROG = "pg"

# "keyless" is an unwritten explicit opt-out; never advertised or listed.
_BACKEND_VALUES = _PUBLISHED_BACKENDS + ("keyless",)

_COMMANDS = {"create", "update", "rm", "remove", "getconfig", "getsecret",
             "agents", "backends", "personas", "harnesses", "setup", "help", "version"}

_UNIVERSAL = """  -y, --yes         ✅ confirm without prompting
  -n, --no-tty      ⚙️ non-interactive session (no prompts)
  -f, --force       ⚠️ force command (ignore errors)
  -d, --debug[=LVL] ❓ debug level {1|debug (def), 2|info, 3|warning, 4|error}
  -w, --write FILE  💾 write regular output to file (vs stdout)
  -s, --store DIR   💾 agent store root (default: $AGENT_STORE_DIR, $XDG_CONFIG_HOME/agents, $HOME/.config/agents)"""

_MAIN_HELP = f"""Manage configured agents and retrieve their credentials.
Usage: '{PROG} <COMMAND> [ARGS]'

COMMANDS
  create        🛠️ create & install agent
  update        🛠️ update & reinstall agent
  rm, remove    🗑️ remove agent

  getconfig     ⚙️ output agent config (stream)
  getsecret     ⚠️ output agent credential (stream)

  agents        🤖 list installed agents
  backends      ⚙️ list credential backends on system
  personas      🤖 list builtin/installed personas
  harnesses     🤖 list builtin/installed harnesses

  setup         ⚙️ initialize agent store
  help, -h      ❓ show this message & exit
  version, -v   #️⃣ show version number & exit

SWITCHES & OPTIONS
{_UNIVERSAL}

Run 'setup' on first run, and '{PROG} COMMAND help' for command-specific options / arguments.
"""


def _command_help(command):
    if command in ("create", "update"):
        action = "Create & install" if command == "create" else "Update & reinstall"
        return f"""🛠️ {action} agent config & credentials.
Usage: '{PROG} {command} {{NAME|PERSONA+HARNESS|CFGFILE}} [ARGS]'

SWITCHES & OPTIONS
  --name            🆔 name/rename an agent
  --no-wrapper      ⛔ do not install/update shell wrapper
  --token FILE      ⚠️ read a token from FILE
  --no-token        ⛔ set agent.secret to <None>
  --verify          🔒 verify credentials (connection test)
  --path DIR        💾 use non-standard agent directory
{_UNIVERSAL}
"""
    if command in ("rm", "remove"):
        return f"""🗑️ Remove agent configuration from store.
Usage: '{PROG} {command} {{NAME}} [ARGS]'

SWITCHES & OPTIONS
  --purge           ⚠️ remove all traces & credentials
{_UNIVERSAL}
"""
    if command == "getconfig":
        return f"""⚙️ Print/send agent config to outstream (def: stdout).
Usage: '{PROG} getconfig {{NAME}} [ARGS]'

SWITCHES & OPTIONS
  --resolve         📑 Output fully resolved configuration
{_UNIVERSAL}
"""
    if command == "getsecret":
        return f"""⚠️ Print/send agent credential to outstream (def: stdout).
Usage: '{PROG} getsecret {{NAME}} [ARGS]'

SWITCHES & OPTIONS
{_UNIVERSAL}
"""
    if command == "setup":
        return f"""⚙️ Initialize agent store & set up backend (if applicable).
Usage: '{PROG} setup [ARGS]'

SWITCHES & OPTIONS
  --credroot ROOT   🔒 credential entry prefix (default: 'agents')
  --backend PROG    🔒 set credential backend {{pass,gopass,prs,text}}
{_UNIVERSAL}
"""
    return _MAIN_HELP


def _help_target(argv):
    """The command whose help was requested, '' for the main page, or None."""
    if not argv:
        return ""
    first = argv[0]
    if first in ("-h", "--help", "help"):
        if len(argv) > 1 and argv[1] in _COMMANDS:
            return argv[1]
        return ""
    for index, token in enumerate(argv):
        if token in ("-h", "--help"):
            for candidate in argv[:index]:
                if candidate in _COMMANDS:
                    return candidate
            return ""
    command = _canonical(first) if first in _COMMANDS else None
    if command is not None and argv[1:] == ["help"]:
        return command
    return None


def _canonical(command):
    return {"remove": "rm"}.get(command, command)


def _debug_level(value):
    levels = {"1": "debug", "2": "info", "3": "warning", "4": "error",
              "debug": "debug", "info": "info", "warning": "warning", "error": "error"}
    try:
        return levels[value.lower()]
    except KeyError:
        raise argparse.ArgumentTypeError("choose 1|debug, 2|info, 3|warning or 4|error") from None


def _normalize_debug(argv):
    # `-d`/`--debug` must not consume the following token as its level.
    return ["--debug=debug" if token in ("-d", "--debug") else token for token in argv]


def _backend_value(value):
    if value not in _BACKEND_VALUES:
        raise argparse.ArgumentTypeError("choose pass, gopass, prs or text")
    return value


def _add_universal(parser, *, suppressed):
    hide = argparse.SUPPRESS if suppressed else None
    parser.add_argument("-y", "--yes", action="store_true",
                        default=argparse.SUPPRESS if suppressed else False)
    parser.add_argument("-n", "--no-tty", action="store_true",
                        default=argparse.SUPPRESS if suppressed else False)
    parser.add_argument("-f", "--force", action="store_true",
                        default=argparse.SUPPRESS if suppressed else False)
    parser.add_argument("-d", "--debug", metavar="LVL", type=_debug_level, default=hide)
    parser.add_argument("-w", "--write", metavar="FILE", default=hide)
    parser.add_argument("-s", "--store", metavar="DIR", default=hide)


def _parser():
    parser = argparse.ArgumentParser(prog=PROG, add_help=False,
                                     usage=f"{PROG} <COMMAND> [ARGS]")
    _add_universal(parser, suppressed=False)
    subs = parser.add_subparsers(dest="command", metavar="COMMAND")
    for name in ("create", "update"):
        sub = subs.add_parser(name, add_help=False)
        _add_universal(sub, suppressed=True)
        sub.add_argument("target", metavar="TARGET")
        sub.add_argument("--name", metavar="NAME")
        sub.add_argument("--no-wrapper", action="store_true")
        token = sub.add_mutually_exclusive_group()
        token.add_argument("--token", metavar="FILE")
        token.add_argument("--no-token", action="store_true")
        sub.add_argument("--verify", action="store_true")
        sub.add_argument("--path", metavar="DIR")
    remove = subs.add_parser("rm", aliases=["remove"], add_help=False)
    _add_universal(remove, suppressed=True)
    remove.add_argument("name", metavar="NAME")
    remove.add_argument("--purge", action="store_true")
    config = subs.add_parser("getconfig", add_help=False)
    _add_universal(config, suppressed=True)
    config.add_argument("name", metavar="NAME")
    config.add_argument("--resolve", action="store_true")
    secret = subs.add_parser("getsecret", add_help=False)
    _add_universal(secret, suppressed=True)
    secret.add_argument("name", metavar="NAME")
    for name in ("agents", "backends", "personas", "harnesses"):
        sub = subs.add_parser(name, add_help=False)
        _add_universal(sub, suppressed=True)
    setup = subs.add_parser("setup", add_help=False)
    _add_universal(setup, suppressed=True)
    setup.add_argument("--credroot", metavar="ROOT")
    setup.add_argument("--backend", metavar="PROG", type=_backend_value)
    return parser


def _is_source(value):
    return Path(value).suffix.lower() in {".cfg", ".tmpl"}


def _read_token(filename):
    """Read a bounded regular file; do not quote its contents in diagnostics."""
    path = Path(filename).expanduser()
    descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
    with os.fdopen(descriptor, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("--token requires a regular file")
        body = stream.read(_TOKEN_LIMIT + 1)
    if len(body) > _TOKEN_LIMIT:
        raise ValueError("token file is too large")
    try:
        token = body.decode("utf-8").strip()
    except UnicodeError:
        raise ValueError("token file must contain UTF-8 text") from None
    if not token:
        raise ValueError("token file is empty")
    if any(char in token for char in "\r\n\x00"):
        raise ValueError("token file must contain one token on a single line")
    return token


def _confirm(name, *, purge=False):
    from .installation import _is_interactive

    if not _is_interactive():
        return False
    if purge:
        question = (f"Remove agent {name!r}, its configuration, wrapper, "
                    "and stored credential?")
    else:
        question = f"Remove agent {name!r}, its configuration and wrapper?"
    try:
        answer = input(question + " [y/N]: ")
    except EOFError:
        return False
    return answer.strip().lower() in {"y", "yes"}


def _definition(path):
    from .composition import read_document

    path = Path(path).expanduser()
    if not path.is_file():
        raise ValueError(f"agent source must be a regular file: {path}")
    tree = read_document(path.resolve())
    if (tree.root.kind != "mapping" or set(tree.keys()) != {"agent"}
            or tree["agent"].kind not in {"mapping", "slot"}):
        raise ValueError("an agent source must contain only an agent mapping or named slot")
    return tree


def _stored_config(store, name):
    path = store.locate(name) / "agent.cfg"
    if not path.is_file():
        raise ValueError(f"stored agent.cfg must be a regular file: {path}")
    return path


def _source_name(tree):
    branch = tree["agent"].overrides if tree["agent"].kind == "slot" else tree["agent"]
    if "name" not in branch or branch["name"].kind != "scalar" or branch["name"].type != "str":
        raise ValueError("source needs a literal agent.name, or choose one with --name")
    return branch["name"].value


def _agent_for_pair(store, target):
    from .identifiers import validate_id

    persona, harness = target.split("+", 1)
    validate_id(persona, kind="persona")
    validate_id(harness, kind="harness")
    matches = []
    for name in sorted(store.agents()):
        resolved = store.load(name)["agent"]
        if (resolved["persona"].get("name") == persona
                and resolved["harness"].get("name") == harness):
            matches.append(name)
    if not matches:
        raise ValueError(f"no registered agent matches {persona}+{harness}")
    if len(matches) > 1:
        raise ValueError(f"{persona}+{harness} matches several agents "
                         f"({', '.join(matches)}); use a name")
    return matches[0]


def _component_listing(store, kind):
    from .composition import DATA_DIR, KIND_DIRS

    directory = DATA_DIR / KIND_DIRS[kind]
    builtin = sorted(path.stem for path in directory.glob("*.tmpl")
                     if path.stem not in {"_BUILTIN_", "_DEFAULT_"})
    shared = store.settings["paths"]["shared"]
    shared = Path(shared) if os.path.isabs(shared) else store.root / shared
    installed_dir = shared / KIND_DIRS[kind]
    installed = sorted(installed_dir.glob("*.tmpl")) if installed_dir.is_dir() else []
    installed_names = {path.stem for path in installed}
    lines = [f"{kind}s:"]
    for name in builtin:
        marker = "builtin (overridden)" if name in installed_names else "builtin"
        lines.append(f"  {name:<16} {marker}")
    for path in installed:
        if path.stem not in builtin:
            lines.append(f"  {path.stem:<16} {path}")
    if not builtin and not installed:
        lines.append("  (none)")
    return "\n".join(lines)


def _emit(args, text, *, sensitive=False):
    if not text.endswith("\n"):
        text += "\n"
    if args.write is None:
        sys.stdout.write(text)
        return
    path = Path(args.write).expanduser()
    flags = os.O_WRONLY | os.O_CREAT | os.O_CLOEXEC | os.O_NOFOLLOW
    flags |= os.O_TRUNC if args.force else os.O_EXCL
    try:
        descriptor = os.open(path, flags, 0o600 if sensitive else 0o666)
    except FileExistsError:
        raise ValueError(f"output file already exists: {path}; use --force to replace it") from None
    except OSError as error:
        raise ValueError(f"cannot write output file: {error.strerror or error}") from None
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        if sensitive:
            os.fchmod(stream.fileno(), 0o600)
        stream.write(text)


def _error_text(error, token=None):
    # UnicodeError can quote raw input; OS failures need only their reason/path.
    if isinstance(error, OSError):
        message = error.strerror or str(error) or "filesystem operation failed"
        if error.filename is not None:
            message += f": {error.filename}"
    elif isinstance(error, UnicodeError):
        message = "configuration is not valid UTF-8 text"
    else:
        message = str(error)
    return message.replace(token, "[redacted]") if token else message


def _run(args, token):
    import yapyon
    from .composition import read_document, read_text
    from .identifiers import validate_id
    from .store import AgentStore, make_agent

    command = _canonical(args.command) if args.command is not None else None
    if command is None:
        sys.stdout.write(_MAIN_HELP)
        return 0
    if command in ("rm", "getconfig", "getsecret"):
        validate_id(args.name)
    elif command in ("create", "update"):
        if args.name is not None:
            validate_id(args.name)
        target = args.target
        if _is_source(target):
            pass
        elif "+" in target:
            persona, harness = target.split("+", 1)
            validate_id(persona, kind="persona")
            validate_id(harness, kind="harness")
        elif command == "create":
            raise ValueError("create needs PERSONA+HARNESS or a source .cfg/.tmpl file")
        else:
            validate_id(target)
    store = AgentStore(root=args.store)

    if command == "setup":
        from .installation import setup_store

        setup_store(store, backend=args.backend, secret_root=args.credroot)
        print(f"Configured agent store {store.root}.")
        return 0

    if command == "agents":
        agents = store.agents()
        if agents:
            lines = ["Registered agents:"]
            lines.extend(f"  {name}\t{path}" for name, path in sorted(agents.items()))
        else:
            lines = ["No registered agents."]
        _emit(args, "\n".join(lines))
        return 0

    if command == "backends":
        from .installation import backend_status

        configured = store.settings["defaults"]["secret"]["backend"]
        lines = [f"Configured secret backend: {configured if configured is not None else 'none'}",
                 "Bundled secret backends (preference order):"]
        for name, path in backend_status():
            lines.append(f"  {name:<7} {path if path is not None else 'not installed'}")
        _emit(args, "\n".join(lines))
        return 0

    if command in ("personas", "harnesses"):
        kind = "persona" if command == "personas" else "harness"
        _emit(args, _component_listing(store, kind))
        return 0

    if command == "getconfig":
        source = _stored_config(store, args.name)
        if args.resolve:
            _emit(args, yapyon.dumps(store.load(args.name)))
        else:
            _emit(args, read_text(source))
        return 0

    if command == "getsecret":
        from .installation import fetch_secret

        manager = store.load(args.name)["agent"]["secret"]
        if not manager:
            raise ValueError(f"Agent {args.name!r} has no credential configured.")
        _emit(args, fetch_secret(manager), sensitive=True)
        return 0

    if command == "rm":
        from .installation import purge_secret, remove_agent

        name = args.name
        store.locate(name)
        resolved = store.load(name)["agent"]
        if not args.yes and not _confirm(name, purge=args.purge):
            print("Cancelled; nothing removed.")
            return 0
        remove_agent(store, name, confirm=True)
        if args.purge:
            manager = resolved.get("secret")
            if manager:
                purge_secret(manager)
            else:
                print(f"Agent {name!r} has no configured credential; nothing to purge.")
        return 0

    if args.name is not None:
        validate_id(args.name)
    if args.path is not None and command == "update":
        raise ValueError("--path applies to create only")
    creating = command == "create"
    target = args.target
    if creating:
        if _is_source(target):
            definition = _definition(target)
            name = args.name if args.name is not None else _source_name(definition)
        elif "+" in target:
            persona, harness = target.split("+", 1)
            validate_id(persona, kind="persona")
            validate_id(harness, kind="harness")
            name = args.name if args.name is not None else f"{persona}_{harness}"
            definition = make_agent(persona, harness, name=name)
        else:
            raise ValueError("create needs PERSONA+HARNESS or a source .cfg/.tmpl file")
        validate_id(name)
        if args.no_token:
            definition.merge(yapyon.parse("agent:\n  secret:= None\n"))
        candidate = store.prepare_create(
            name, definition,
            path=Path(args.path).expanduser() if args.path is not None else None)
    else:
        if _is_source(target):
            definition = _definition(target)
            name = _source_name(definition)
            new_name = args.name
            store.locate(name)
        elif "+" in target:
            name = _agent_for_pair(store, target)
            new_name = args.name
            definition = read_document(_stored_config(store, name))
        else:
            name = target
            validate_id(name)
            new_name = args.name
            definition = read_document(_stored_config(store, name))
        if new_name is not None and new_name != name and new_name in store.agents():
            raise ValueError(f"agent {new_name!r} already exists; choose another --name")
        if args.no_token:
            definition.merge(yapyon.parse("agent:\n  secret:= None\n"))
        candidate = store.prepare_update(name, definition, new_name=new_name)

    from .installation import apply_installation, commit_credential, prepare_installation

    installation = prepare_installation(candidate.resolved, token=token, verify=args.verify,
                                        install_wrapper=not args.no_wrapper)
    commit_credential(installation)
    location = store.commit(candidate)
    name = candidate.name
    try:
        apply_installation(installation)
    except (OSError, UnicodeError, ValueError, yapyon.AkanError, yapyon.Yakamashiwa) as error:
        raise ValueError(
            f"Agent {name!r} configuration was saved at {location}, but installation failed: "
            f"{_error_text(error, token)}. The saved configuration was kept; retry with "
            f"update {name}."
        ) from None
    print(f"{'Created' if creating else 'Updated'} agent {name!r} at {location}.")
    return 0


def main(argv=None):
    """Return an exit status without tracebacks for expected user/configuration errors."""
    argv = list(sys.argv[1:] if argv is None else argv)
    target = _help_target(argv)
    if target is not None:
        sys.stdout.write(_MAIN_HELP if not target else _command_help(target))
        return 0
    if argv and argv[0] in ("-v", "--version", "version"):
        from . import __version__

        print(f"{PROG} {__version__}")
        return 0
    parser = _parser()
    try:
        args = parser.parse_args(_normalize_debug(argv))
    except SystemExit as exit_request:
        return exit_request.code

    import yapyon
    from .installation import set_noninteractive

    set_noninteractive(args.no_tty)
    token = None
    try:
        token = _read_token(args.token) if getattr(args, "token", None) is not None else None
        return _run(args, token)
    except (OSError, UnicodeError, ValueError, yapyon.AkanError, yapyon.Yakamashiwa) as error:
        print(f"Error: {_error_text(error, token)}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Cancelled.", file=sys.stderr)
        return 130
    finally:
        set_noninteractive(False)
