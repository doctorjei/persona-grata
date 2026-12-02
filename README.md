# Persona-Grata

> **Persona-Grata** is a scaffolding utility that binds AI personas to harnesses to produce
> an embodied, functional agent. It helps users connect professional LLM orchestration harnesses
> with customized endpoints.

## Install

Install via pipx, uv, or your other favorite package management tool:

`pipx install persona-grata`

Python 3.11 or newer is required. Install the harness you intend to run separately.
For keyed agents, install and initialize a password manager. Bundled backends support `pass`,
`gopass`, and `prs`; custom backends can be defined in the agent store. For example, on Debian/Ubuntu:

```bash
sudo apt install pass gnupg
```

Keyless agents do not need a password manager.

## Run

`persona-grata` and `pg` are the same command. With no arguments, they show the command overview;
`pg agents` lists registered agents. Creation is explicit and produces one agent, not every pairing
of a persona and its harnesses:

```bash
pg setup                     # Configure a manager before creating a keyed agent
pg create kimi+claude --name scout
pg create ollama+codex --name local_code --no-token
```

After setup, open a new shell or source your shell's startup file, then run the chosen name:

```bash
scout [arguments]
```

Use `pg setup` to configure the store's default password manager. An agent document can select a
different backend. Credential verification is optional; for keyed agents, `--verify` requests a live
check that may incur provider charges. Setup does not prove that a server or harness accepts the
generated configuration.

## Overview: Agents, Personas, & Harnesses

We combine a **persona** (representing the mind and experience) with a **harness** (the mechanism
used to impact the world) to yield an _agent_.

An _agent_ requires not just the ability to _think_, but also the ability to _act_. A _persona_
is that thinking part — its endpoint, models, parameters, and context. A _harness_ supplies
its toolsets and communication mechanisms. A **dialect** describes the wire protocol the two
sides share.

## Usage

### Known Endpoints & Harnesses

Bundled presets supply configuration defaults, not a guarantee that every server implements every
dialect or that every pairing has been tested against a live harness.

| Endpoint for Service | Persona |
|----------------------|---------|
| api.moonshot.ai:443 | kimi |
| api.deepseek.com:443 | deepseek |
| localhost:13305 | lemonade |
| localhost:9931 | llamacpp |
| localhost:1234 | lmstudio |
| localhost:8000 | local_8000 |
| localhost:8080 | local_8080 |
| localhost:11434 | ollama |
| api.minimax.io:443 | minimax |
| api.ai.it.ufl.edu:443 | navigator |

| Application/Tool | Harness |
|------------------|---------|
| Claude Code | claude |
| OpenAI Codex CLI | codex |

### Names & Paths

An agent's name is independent of its persona, harness, and directory. Several agents may use the
same persona and harness. Without `--name`, creation uses `<persona>_<harness>` as its name and
places it in `<agent-store>/entries/<creation-name>/` by default. `paths.entries` changes that
convention; `--path` selects a different agent directory.

The registry maps each name to its absolute directory. Renaming an agent changes its name and
wrapper, not its directory; no symlinks connect names to paths. Names are 1–64 ASCII letters,
digits, and `_`, and cannot start with a digit. Exact lowercase `default` is reserved. Shell reserved
words are valid storage names, but PG refuses to install shell functions for them; use `--no-wrapper`.

### Lifecycle

```bash
pg agents                          # List registered agents
pg getconfig scout                 # Show its stored agent document (read-only)
pg update scout                    # Regenerate an existing agent's configuration
pg update scout --name explorer
pg getconfig explorer --write explorer.cfg
pg rm explorer
```

`create`, `update`, `rm`/`remove`, `getconfig`, `getsecret`, `agents`, `backends`, `personas`,
`harnesses`, and `setup` are separate commands. Creation accepts `PERSONA+HARNESS` or an agent
document; existing-agent operations select one registered name. `getconfig --write FILE` writes a
reusable, unfinished agent document, not a token or a resolved
harness settings file. `pg getsecret NAME` prints only the fetched credential and a newline; failures,
including keyless agents, use stderr and a nonzero exit status. Its stdout is intentionally sensitive.

For custom endpoints or models, write an agent document rather than defining a variant with
CLI flags:

**orion.cfg**

```yapyon
agent<agent._DEFAULT_>:
  name: "orion"
  secret: None
  persona<persona._DEFAULT_>:
    name: "orion"
    desc: "Orion Toolkit"
    mind:
      endpoint: "https://api.cybertron.space"
      model_list: ["alpha-3-on"]
      model_active: "alpha-3-on"
  harness<harness.claude>: {}
```

```bash
pg create orion.cfg
```

`secret: None` explicitly makes this example keyless. Remove that setting to inherit the store's
configured default backend, or select a backend and complete entry as described in the
[Custom Agent Guide](CUSTOM_AGENTS.md#credentials-updates--export).
The shipped [agents-example.yaml](agents-example.yaml) is also a single-agent **yapyon** document;
copy it to a `.cfg` or `.tmpl` file before using it with the CLI.

### Parameters Summary

| Parameter | Purpose |
|-----------|---------|
| `--yes`, `-y` | Confirm without prompting |
| `--no-tty`, `-n` | Non-interactive session; never prompt |
| `--force`, `-f` | Override dangerous or unpredictable refusals, such as replacing a `--write` file |
| `--debug[=LVL]`, `-d` | Debug level: `1`/`debug` (default), `2`/`info`, `3`/`warning`, `4`/`error` |
| `--write FILE`, `-w` | Write regular output to FILE instead of stdout |
| `--store DIR`, `-s` | Select the agent-store root |
| `--name NAME` | Choose a creation name or rename an existing agent |
| `--no-wrapper` | Skip shell-wrapper installation |
| `--token FILE` | Read a token from a supplied file and store it through the manager |
| `--no-token` | Make the agent explicitly keyless |
| `--verify` | Request live credential verification for keyed agents; off by default |
| `--path DIR` | Select the agent directory (create only) |
| `--purge` | With `rm`/`remove`, delete the stored credential as well |
| `--resolve` | With `getconfig`, output the fully resolved configuration |
| `--credroot ROOT` | Credential entry prefix during setup (default: `agents`) |
| `--backend NAME` | Select `pass`, `gopass`, `prs`, or `text` during setup |

`--path` is creation-only. `--token` and `--no-token` are mutually exclusive. `--write` refuses to
replace an existing file unless `--force` is given; `getsecret` output is written with mode 0600.
See `pg COMMAND help` for command-specific options and arguments.
Removal deletes the registered agent directory, including files you added, and its wrapper. If the
directory is a symlink, only the link is removed, not its target. Shared components and password-manager
entries are retained unless `rm --purge` is used.

## Agent Store & Configuration

The root is selected by `--store`, otherwise `AGENT_STORE_DIR`, then `$XDG_CONFIG_HOME/agents`,
then `~/.config/agents`. `<agent-store>/agent_store.cfg` contains explicit store-setting overrides
and the name-to-path registry; packaged defaults supply omitted settings. Default credential settings
are `defaults.secret.backend` and `defaults.secret.root`. Installed agents have
`<agent-directory>/agent.cfg` and `<agent-directory>/harness/`.
Source dependencies live beneath the configured `paths.shared` include root, normally
`<agent-store>/shared/`. Every qualified label uses that same root: `persona.kimi` selects
`shared/persona/kimi.tmpl`, including from another shared file. Only used components are provisioned
during explicit creation/setup; reads never fall back to the package catalog or copy missing files.

Packaged sources use the same namespace layout: `data/<kind>/<name>.tmpl`. Each category has a
`_BUILTIN_` template for its baseline and a `_DEFAULT_` forwarding template. Concrete presets inherit
through `_DEFAULT_`, whose guarded references contribute configured defaults when present.
These are ordinary source documents, not extra precedence tiers or instructions to distribute settings.

Documents use [yapyon](https://pypi.org/project/yapyon/) (version 0.6.6 or newer within the 0.6 series), not YAML:
quote strings, use `None` / `True` / `False`, and write references as `y"{persona.mind.endpoint}"`.
Named slots such as `persona<persona.kimi>` compose presets; `(persona.mind.model_list)` copies
a whole value without converting it to text. Runtime supplies the agent directory, effective store
defaults, and default secret backend; credential operations use each agent's selected backend.
Agent documents cannot set `agent.path`.

This version targets candidate profile `agents-yapyon-v0.6.6`. Defaults use ordinary
yapyon composition; candidate-standard adoption remains separate from these checks.
`agents-yapyon-v0.6.5` is accepted as the declared minimum compatible read marker without
relabeling; `v0.1`, unknown and newer markers are unsupported, and a marker edit is not a migration.
Defaults are specification,
then store-config, then file settings; a reused base is ordinary file source, not a fourth tier.
Keyless selection does not clear authored authentication references or prove a native client can
start without a key. Native/client/provider acceptance remains separate from store resolution.

Saved documents preserve unfinished slots and expressions, but their comments and layout are
normalized. Safe merges are compacted; necessary slot/composition layers remain explicit. Source
that cannot be saved faithfully is refused rather than written with different semantics.
See the [Config Reference Manual](CONFIG_REFERENCE.md) for fields, store layout, and migration.

### Security

Tokens are held by each agent's selected password manager, not copied into plaintext token files or
`.secret_path` pointers. Generated wrappers fetch the key at launch. A foreground launch with a
terminal or display may prompt through the manager; background or automated launches are time-bounded
when `timeout(1)` is available, and with no terminal or display the bundled backends fail fast instead
of hanging on a cold protected key. `--token FILE` is an input source, not a file-token backend.
An explicit keyless agent neither fetches nor stores a key. If no secret setting or default backend is
configured at creation, keyless operation is saved and reported; configuring a default backend later
does not silently give that existing agent credentials. Named and inline backend selections remain explicit.

No live harness or paid-endpoint validation is implied by the bundled presets or offline tests.

## License & Contributing

Persona-Grata is released under the **GNU General Public License v3.0 or later**; see
[LICENSE.md](LICENSE.md).

Contributions generated in whole or in part with AI tools are welcome, subject to the
[project's AI policy](AIPOLICY.md).
