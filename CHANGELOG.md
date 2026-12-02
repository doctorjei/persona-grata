# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Releases adhere to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html); pre-releases are spelled in
[PEP 440](https://peps.python.org/pep-0440/) style — `0.0.3.dev1`, not `0.0.3-dev.1` — so that
`pip` excludes them unless `--pre` is passed.

## [Unreleased]

### Changed

- Adopt candidate profile `agents-yapyon-v0.6.6` as the written marker. Reads accept the declared
  minimum compatible read marker `agents-yapyon-v0.6.5` without relabeling; `v0.1`, unknown and
  newer markers remain unsupported, and a marker edit is not a migration.
- `rm --purge` also removes an emptied plaintext-backend `paths.secret_store` directory. A failed
  credential removal still fails the purge; a nonempty or already-missing directory is left as is.
- Bound credential fetches by interaction context: no bound only when the invocation expects direct
  user interaction (foreground; `-n/--no-tty` opts out) and a terminal or display is available.
  Background and automated reads are bounded (PG's own reads by an internal timeout; the wrapper by
  `timeout(1)` when available); launches with nothing to prompt on apply per-backend fail-fast guards
  (pass, gopass, prs), so a cold protected key errors instead of hanging, and a wrapper timeout names
  `gpgconf --kill gpg-agent`.
- Every credential fetch prints `Fetching key from <backend>...` / `Key fetched.` on standard error
  (the wrapper prefixes both with `persona-grata:`). `pg getsecret` keeps its stdout-only credential
  contract and manager diagnostics stay suppressed.
- Setup key selection lists usable encryption-capable secret keys and asks which to use or whether to
  create one; creation runs gpg's own interactive generation. `pass` and gpg-backed `gopass` own this
  interview.
- `gopass` setup no longer offers the age crypto option (gpgcli and plaintext remain). Existing age
  stores remain readable and fetchable; create one with `gopass setup --crypto age`.
- `prs` setup delegates to the tool's own recipient flow (`recipients generate` when no usable key
  exists, `recipients add --secret` otherwise) instead of asking its own key-source question.

## [0.0.8] — 2026-11-10

### Changed

- **Breaking:** implement candidate `agents-yapyon-v0.6.5`; old markers are rejected without aliases
  or automatic migration. Registry paths use `paths.shared` / `paths.entries`, and environment policy
  uses `env_vars.from_host` / `env_vars.additions`.
- Resolve qualified includes from one configured shared root (`persona.kimi` → `shared/persona/kimi.tmpl`),
  including nested/deeper labels and retained agent inheritance. Reads do not use the package catalog.
- Require yapyon 0.6.6 or newer within the 0.6 series for guarded reference contributions (`!`).
- Compose specification-defined defaults through ordinary yapyon merges below file settings. `:` combines
  compatible values; `:=` replaces or clears them. Preserve explicit None, empty data and deferred source.
- Preserve authored authentication references/native entries regardless of secret selection. Storage
  accepts shell words; wrapper installation refuses names it cannot expose safely.
- Native `config_file` values are relative to the fixed harness directory.
- Package templates under singular `data/<kind>/<name>.tmpl` paths. Concrete presets inherit through
  `_DEFAULT_` into `_BUILTIN_`; guarded `_DEFAULT_` references forward configured values when present.

### Fixed

- Codex omits an unused `env_key` through explicit conditional/output-copy filtering instead of emitting
  an empty variable name; raw configuration is retained.
- Detect intervening include-source edits during prepared writes, including semantically equal edits.
- Align packaged lookup, generated/example includes and CI/release wheel checks with the current catalog.
  Compose the model-test fixture through the full inheritance chain and fail exhaustive discovery if a
  bundled category or persona/harness inventory is empty.

- Accept deferred component/record values and computed schema keys without premature shape restrictions.
- Preserve exact Unicode literal keys, including distinct composed and decomposed spellings.
- Prevent shared-catalog containment and native ownership-marker collisions; retain preparation-time
  source signatures and use one source baseline during rename.
- Scope native-data registry overlay rules to harness fields, not identically named protocols.
- Allow read-only secret backends when an existing credential requires no write operation.

## [0.0.7] — 2026-11-08

### Added

- Per-agent credential backends: inherit the store default, select a named/custom component, or supply
  a complete inline backend. Credential preflight, imports, wrappers, and `--get-secret` use that selection.
- `secret.root: None` omits the entry prefix, using the registered agent name alone. This remains
  distinct from `secret: None`, which makes an agent keyless.

### Changed

- **Breaking:** store defaults now use nested `defaults.secret.backend` and `defaults.secret.root`;
  the former flat `secret_backend` and `secret_root` settings are not accepted.
- Ship canonical store defaults in `data/agent_store-defaults.cfg`. Registry writes preserve explicit
  nested overrides, including `None` and empty lists, without copying inherited defaults into the file.
- Derive default credential entries from the configured root and registered agent name, not the
  directory basename. Explicit complete-entry overrides are used verbatim, without an extra prefix.
  Renaming follows the name-derived expression but does not move password-manager records.
- Require yapyon 0.6.5 or newer within the 0.6 series for native conditional entry expressions.

### Fixed

- Check the plural `data/secrets/` preset path and canonical defaults asset in CI and release wheel guards.

## [0.0.6] — 2026-11-07

### Added

- `--get-secret NAME` reads an agent's credential through its configured password manager without
  changing the agent store. Success prints only the credential; keyless agents and failed reads return an error.

### Changed

- Require yapyon 0.6.4 or newer within the 0.6 series for recursive source compaction, corrected
  empty-override and `None` precedence semantics, and explicit `__not_none__()` filtering.
- Claude renders a recursively cleaned copy of `config_store`, omitting `None` fields and list elements
  while retaining the original data, empty containers, zero, and false values.
- Default password-manager entry prefix to `agents`; retain explicitly configured prefixes, including empty ones.
- Write short store settings and agent paths before environment policy, with the long `env_allow` list last.

### Fixed

- Assign the invocation-owned runtime agent path as a scalar rather than filling a dictionary-override slot.
- Inherit dialect selection from the base harness instead of repeating the expression in each preset.

## [0.0.5] — 2026-11-01

### Changed

- **Breaking:** agents are single, independently named persona/harness compositions, not entries in
  a persona-by-harness matrix. Create them explicitly with `--create`; no arguments lists the store,
  and an existing name displays its saved document. `--update` reinstalls an agent, `--remove` removes
  one, and `--export FILE` exports one. Endpoint/model override flags and legacy selectors are removed.
- **Breaking:** the agent-store root is `AGENT_STORE_DIR`, `$XDG_CONFIG_HOME/agents`, or
  `~/.config/agents`, with explicit `--store` override. `<agent-store>/agent_store.cfg` maps names to absolute paths;
  the default agent directory is `store/<creation-name>`. Renaming does not move files or use symlinks.
  The registry uses `format: "agents-yapyon-v0.1"`; legacy persona-store/agent-name schemas are not read.
- **Breaking:** installed `<agent-directory>/agent.cfg` and presets use yapyon slots. Runtime owns `agent_path` and
  `secret_backend`; `agent.path` is refused. Composed, in-use components are stored under `personas/`,
  `harnesses/`, `dialects/`, and `secrets/`, rather than copying a template library.
- **Breaking:** credentials are per agent, using the store's `pass`, `gopass`, or `prs` backend.
  `agent.secret: None` is explicitly keyless; a mapping optionally selects an entry. Plaintext token
  backends and `.secret_path` pointers are removed. Removal retains password-manager entries.
- Require yapyon 0.6.0 or newer within the 0.6 series. Saved unfinished documents retain slots and expressions through
  `Tree.to_source()`; comments/layout are normalized, and unsafe deferred merges are refused.
- Require yapyon 0.6's explicit `:=` replacement for inherited dialect disables, keyless CLI
  overrides, and complete model/capability-list replacement. Regular mappings and initial empty/None
  defaults retain ordinary composition behavior.
- Bundled harnesses use yapyon comprehensions for dialect selection and Codex model tables, without
  pg-specific function calls. Native output serializes `config_store` directly, without pruning empty
  or unset values; null handling follows the native serializer.
- Public configuration examples and documentation checks now follow the agent-first format.
  Bundled presets and offline tests do not claim live harness or paid-endpoint validation.
- The Goose harness preset is no longer bundled; the current harness catalog contains Claude Code
  and Codex CLI.

### Added

- `--setup` for store-level password-manager setup, `--path` for a custom creation directory, and
  optional `--verify` for live API verification. Token files are import sources, not credential stores.
- Codex model tables generated from a persona's ordered model list.

## [0.0.4.post1] — 2026-10-24

### Fixed

- Bound yapyon to `>=0.4.0,<0.5` for the 0.0.4 line, which uses its pre-0.5 mapping API.

## [0.0.4] — 2026-10-23

### Added

- Secret backends: a persona's API key is held by the password manager you already use, rather
  than by a file persona-grata writes. Three ship — `pass`, `gopass`, and `prs` — and each is an
  ordinary preset (`data/secret/<name>.secret.tmpl`) declaring the commands to fetch and store a key, so a
  site can add its own. persona-grata never invokes `gpg` itself and has no opinion about the
  encryption: whatever wrote the store reads it back.
- `secret_backend` names which manager holds every persona's key. One store uses one manager, so
  it is set once for the store rather than per persona; a persona supplies only its `entry`.
- `$PERSONA_STORE_DIR` locates the persona store, falling back to `$XDG_CONFIG_HOME/personas` and
  then `~/.config/personas`. An explicit `persona_store` setting still outranks all three.
- `<persona_store>/persona_store.cfg` holds settings that generalise across every persona in a
  store. It is read from wherever the store is, so its settings travel with a relocated store, and
  it layers between the shipped presets and your own agents file — for personas too, so a
  store-wide tweak to a shipped persona takes effect.
- `env_allow` and `env_add`, in `<persona_store>/persona_store.cfg` only, decide which environment variables a
  document may read. The default is the standard set (`HOME`, `PATH`, the `XDG_*` directories, and
  so on); `HOME`, `XDG_CONFIG_HOME`, and `PERSONA_STORE_DIR` are always readable.

### Changed

- **Breaking:** agents files, presets, and `<persona_store>/persona_store.cfg` are
  [yapyon](https://pypi.org/project/yapyon/), not YAML. Most files need only their strings quoted.
  What yapyon refuses, each with a message naming the line and the fix:
  - unquoted strings — `model: kimi-k3` must be `model: "kimi-k3"`, `personas: [kimi]` must be
    `personas: ["kimi"]`;
  - `null`, `~`, `true`, `false` — write `None`, `True`, `False`;
  - block scalars (`|`, `>`), anchors and aliases, `---` separators, tab indentation, duplicate keys,
    quoted keys, dotted keys, and an empty file.
- **Breaking, and silent:** these load without error but mean something different than before:
  - references are spelled `y"{path}/token"`; the old `"{{path}}/token"` and `"${{path}}/token"`
    are now plain text, as is `$HOME` in a plain string — write `y"{$HOME}/keys"`;
  - a document may read only the environment variables the store allows (see `env_allow` /
    `env_add`); an unlisted `{$MY_VAR}` is refused by name;
  - an unquoted number is spliced as its value, so `version: 3.10` renders as `3.1` — quote it;
  - `__AS_JSON__()` writes containers that fit in 100 columns on one line;
  - `__MATCH_FIRST__(...)` is now `match_first(...)`.
- **Breaking:** names of personas, harnesses, dialects, and agents are 1–64 ASCII letters, digits,
  and `_`, and may not start with a digit — kanibako's rule, adopted so a persona one tool accepts
  the other can see. Non-ASCII names, longer ones, and ones starting with a digit are refused.
- **Breaking:** an agent with no chosen name is installed as `<persona>_<harness>` (e.g.
  `kimi_claude`) rather than `<persona>-<harness>`, so every command is a valid name in any POSIX
  shell. Re-running setup replaces the old command; `--remove` finds either.
- **Breaking:** Python 3.11 or newer is required (was 3.9), matching yapyon's own floor.
- PyYAML is no longer a dependency.

- **Breaking:** the chosen-name registry is now `<persona_store>/agent_names.cfg`, renamed from
  `agent_names.yaml`. Names recorded by 0.0.3 are not read; re-run `--name` to restore them.

## [0.0.3] — 2026-09-19

### Added

- Dialects: the wire protocol an endpoint speaks, declared on both sides and negotiated between
  them. A persona says **where** it serves each one (`mind.dialects`, seeded from a
  `dialect.*.yaml` registry and defaulting to the endpoint root); a harness says **which** it can
  speak, best first (`supported_dialects`). Three ship — `anthropic`, `chat`, and `responses` —
  and a site can add its own, since dialects are ordinary presets. Placement is now stated once,
  as a fact about the endpoint: kimi and minimax declare `/anthropic` in one place instead of
  repeating it under every harness that speaks it.
- The Codex harness negotiates rather than assuming: it prefers Responses, falls back to Chat, and
  `wire_api` names whichever it got.
- An agent may be named by its **designation**, `<persona>+<harness>` — `pg kimi+claude` is
  `pg kimi claude`. A designation names one agent, so it settles the harness on its own.
- `--name NAME` gives an agent a **name** of your choosing and installs it as the command `NAME`.
  A name is how an agent is invoked, so it replaces `<persona>-<harness>` rather than adding a
  second command, and naming an agent again renames it. It is accepted wherever a designation is,
  so `pg -r NAME` removes that agent and releases the name. An agent that is never named keeps its
  designation as its name. Chosen names are recorded in `<persona_store>/agent_names.yaml`.
- Template references may carry `[...]` subscripts, which index by another reference — resolved in
  the scope of the node holding the template, so `{{mind.dialects[protocol].api_uri}}` reads "the
  entry named by *my* protocol". Subscripts chain, index mappings by key and lists by position.
- `__MATCH_FIRST__(key_set, items)` returns the first member of `key_set` that appears among
  `items`' keys, reading the list as a preference order. Unlike a serializer it is the whole
  reference rather than the end of one, and its arguments may resolve to containers.
- A subscript may be written as a literal integer: `{{rows[1]}}` is position 1, `{{rows[-1]}}` the
  last. Previously only a reference could index a list.
- ash and dash are supported: their wrapper goes in `~/.profile`. An unrecognised `$SHELL` is now
  reported rather than silently given `.bashrc`.

### Changed

- **Breaking:** every harness must declare `supported_dialects`. Its URI and its key-verification
  settings both come from the negotiated dialect, so a harness declaring none has neither. A
  hand-written harness in an agents.yaml needs the new key.
- **Breaking:** `base_uri` and the harness-level `verify` block are gone. The mount is now
  `{{mind.dialects[protocol].api_uri}}`, and `verify` belongs to the dialect
  (`mind.dialects.<name>.verify`) — how to check a key is a property of the protocol, not of the
  harness that speaks it.
- **Breaking:** a persona, harness, or dialect name may now contain only letters and digits (in any
  language), `-`, and `_`; `default` is reserved. An agents.yaml using anything else — a dotted
  name such as `kimi.k3`, most often — needs renaming. See Fixed, below.
- Naming no harness (`pg agents.yaml kimi`) sets up the ones the endpoint can actually serve, and
  names the ones it skips, rather than failing over a single pairing that cannot work. Naming a
  harness explicitly still fails if that pairing is impossible, and a persona no harness can speak
  to is an error either way.
- `verify.url` is now `verify.check_uri`, matching the `*_uri` naming used for the other endpoint
  URLs. A hand-written agents.yaml that sets it needs the new name.
- Only the persona-and-harness pairings actually being acted on are built. Every persona is still
  assembled, so absolute references such as `{{personas.kimi.mind.model}}` keep resolving; what no
  longer resolves is a reference *into* another persona's harness settings. Resolution is
  all-or-nothing, so this is what stops one unusable pairing from breaking unrelated commands.

### Fixed

- A persona, harness, or dialect name containing `.` or `/` was accepted, and a name becomes a
  directory: `pg --endpoint … --no-token .. claude` wrote the harness config outside the persona
  store entirely, where `--remove` would then have pointed. Names are now held to one rule —
  letters and digits in any language, plus `-` and `_` — shared with kanibako, which reads this
  store. `default` is reserved.
- The Codex preset verified API keys against `/v1/chat/completions` while telling codex to speak
  Responses. Against an endpoint serving both, this was invisible; against one serving only Chat,
  the key check passed and the agent still failed. Each dialect now carries its own verification
  settings, so the protocol checked is the protocol spoken.
- A list of mappings now renders as a TOML array of tables, not a quoted repr.
- A persona with no token (None) set up cleanly but couldn't start.
- `--remove` left an empty persona directory behind, which then refused `--create`.
- An out-of-range list index crashed with a `KeyError` instead of failing as a template error.

## [0.0.3.dev1] — 2026-09-14

A development snapshot of everything listed under [0.0.3] above, published so the dialect,
designation and naming work can be installed and exercised before 0.0.3 is settled. It is a
pre-release, so `pip install persona-grata` does not select it; use `pip install --pre`.

**It carries breaking changes.** A hand-written agents.yaml needs `supported_dialects` on every
harness, has no `base_uri` or harness-level `verify` to set, and may not use a name containing `.`
or `/`. See Changed and Fixed under [0.0.3] for the migration in each case.

## [0.0.2] — 2026-09-10

### Added

- `pg` as a shorter alias for the `persona-grata` command.
- `--remove` / `-r` removes an agent: the shell wrapper and the harness's config directory. Once
  every harness for a persona is gone, offers to delete its stored API token. Refuses to delete a
  home or root directory even if a config points there.
- Goose harness preset. `GOOSE_PATH_ROOT` re-roots goose's whole directory tree, so each persona
  gets its own config, data, and state — the same isolation `CODEX_HOME` gives the Codex CLI. The
  config lands at `$GOOSE_PATH_ROOT/config/config.yaml`; the API key stays in the environment,
  which keeps it out of both that file and the shared system keyring.
- Define a persona from the command line, with no config file to write: `--endpoint`, `--model`,
  `--desc`, and `--no-token`. Chiefly for pointing an agent at a locally-run model —
  `pg --endpoint http://localhost:11434 --model llama3 --no-token ollama claude`.
- `--create`, `--update`, and `--export FILE` are three mutually exclusive modes, each failing
  rather than guessing: `--create` writes a new persona and fails if the name is taken,
  `--update` changes an existing one and fails if it does not, and `--export` writes the
  configuration to a file and sets nothing up. `--create` is the default, and worth naming only
  to make a script's intent explicit.
- `--export FILE` loads the persona first, applies any replacements, and writes the result as an
  editable template — so `pg --export mine.yaml kimi` dumps kimi's own settings as a starting
  point. The file is edited as text, leaving comments and formatting intact, and a persona it
  already defines is left as written.
- `--token FILE` reads the API key out of `FILE` instead of prompting for it, so a setup can run
  unattended. The key is verified and stored exactly as a typed one, and `FILE` itself is only
  read. Naming it is an instruction to set the token, so an existing one is replaced without
  asking and a re-run is idempotent. Refused where it would contradict something rather than
  resolved: alongside `--no-token`, with `--export` or `--remove`, and against a persona
  configured to store no token.
- `--interactive` / `-i` asks for a persona's settings instead of taking them as the flags above,
  then offers to save the result — so an agent can be set up with neither a config file nor a
  command to look up. Not a mode of its own: it supplies only what was not already given, and so
  combines with `--create`, `--update`, and `--export`. A name that is taken or unusable, an
  unknown harness, or an endpoint with no scheme is re-asked rather than fatal.
- `--remove <persona>` now works for a persona that exists in the store but in no config file,
  which is what a command-line definition produces. Everything removal needs derives from the
  persona id, so the flags no longer have to be repeated just to undo a setup. An unknown name
  with nothing in the store is still an error rather than a silent success.
- `agent_desc` harness setting: the display name for an agent, defaulting to
  `<persona>-<harness>` — the same string as the installed wrapper's command, so what setup
  prints is what you type to run it.
- `__AS_YAML__()` serializer, rendering a `config_store` subtree as block-style YAML with keys in
  declaration order.
- `wrapper_env` harness setting: extra environment variables exported by the shell wrapper, for
  harnesses configured by environment rather than by a config file.
- Unknown settings keys are reported as warnings instead of being silently ignored. Persona and
  harness *names* are unrestricted, and `config_store` remains free-form.
- `$$` escapes a literal `$`, so a value may contain text that would otherwise read as an
  environment macro.
- `verify.body` is declared in the harness schema.
- Continuous integration: tests on Python 3.9/3.11/3.13, plus a packaging job that verifies the
  preset library ships in the wheel and that both console scripts run.
- Presets for locally-run inference servers: `local_ollama`, `local_llamacpp`, `local_lmstudio`,
  `local_lemonade`, and the port-named `local_8000` and `local_8080` for the families that share
  those ports. Each is keyless, so `pg local_ollama claude` needs no API key and no config file.

### Changed

- The leading argument is treated as a config file only when named `*.yaml` / `*.yml`. Previously
  any existing file matched, so a stray file could turn `pg kimi` into a request to load a config
  named "kimi".
- Naming neither a persona nor a configuration file is now an error listing the personas on offer,
  rather than a request to set up every shipped preset against every harness — which, with the
  local presets above, would be 27 agents for endpoints most users have no account on and servers
  they are not running. A configuration file is still an expressed intent, so `pg agents.yaml`
  continues to mean every persona it declares.
- An endpoint with no `http://` or `https://` scheme is reported before anything is written.
  Every harness issues HTTP against that value once installed, so a bare host is an unusable
  agent rather than merely an unverifiable one.

### Removed

- The `disposition` (system prompt) placeholder from the kimi preset; no harness rendered it.

### Fixed

- A schemeless endpoint reached `urllib` as e.g. `127.0.0.1/v1/messages` and escaped as an
  unhandled `ValueError`: key verification built its request outside the block meant to tolerate
  an unreachable endpoint. A `verify.url` that cannot be parsed now degrades like any other
  failure to reach the host.
- The harness example in `CONFIG_REFERENCE.md` used a bare `...` line, which is YAML's
  end-of-document marker, so the block could not be parsed as written.
- `CUSTOM_AGENTS.md` now covers adding and removing harnesses: the `None` opt-out, rendering a
  config file from `config_store` with a serializer, and configuring a harness by environment
  with `wrapper_env`.

## [0.0.1] — 2026-08-06

First release.

### Added

- Bind a persona (endpoint, model, and settings) to a harness to produce a runnable agent, with
  shipped presets for the kimi, minimax, and navigator endpoints and the Claude Code and Codex CLI
  harnesses.
- Layered configuration: global defaults, persona defaults and presets, harness defaults and
  presets, then user overrides — most specific wins.
- Template engine with hierarchical `{{...}}` resolution (scope-aware lookup, `__PARENT__` /
  `__KEY__` / `self`), single-pass `$FOO` environment macros, templated dict keys, and
  `__AS_JSON__()` / `__AS_TOML__()` serializers for rendering harness config files.
- API key verification against the endpoint before anything is written; tokens stored with `0600`
  permissions and referenced by path via a `.secret_path` file.
- Shell wrapper installation into `.bashrc` / `.zshrc`, launched as `<persona>-<harness>`.

[Unreleased]: https://github.com/doctorjei/persona-grata/compare/v0.0.4.post1...HEAD
[0.0.4.post1]: https://github.com/doctorjei/persona-grata/compare/v0.0.4...v0.0.4.post1
[0.0.4]: https://github.com/doctorjei/persona-grata/compare/v0.0.3...v0.0.4
[0.0.3]: https://github.com/doctorjei/persona-grata/compare/v0.0.2...v0.0.3
[0.0.3.dev1]: https://pypi.org/project/persona-grata/0.0.3.dev1/
[0.0.2]: https://github.com/doctorjei/persona-grata/commits/main/
[0.0.1]: https://pypi.org/project/persona-grata/0.0.1/
