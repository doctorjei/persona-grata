"""Credential reads use the saved backend without installation or secret-bearing diagnostics."""

import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import Mock

import pytest
import yapyon

from persona_grata import AgentStore, cli, installation, make_agent
from persona_grata import yapyon_io as yio


TOKEN = "FAKE_PG_READER_TEST_VALUE"


def snapshot(root):
    return {str(path.relative_to(root)): (path.stat().st_mode, path.read_bytes())
            for path in root.rglob("*") if path.is_file()}


@pytest.fixture
def reader_store(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("AGENT_STORE_DIR", str(tmp_path / "agents"))
    store = AgentStore()
    store.configure(defaults={"secret": {"backend": "pass", "root": "team/agents"}})
    definition = yapyon.merge(make_agent("minimax", "claude"), yapyon.parse(
        'agent:\n  secret<>:\n    entry: "folder/key with spaces;not-a-command"\n'))
    store.create("scout", definition)

    def forbidden(*args, **kwargs):
        pytest.fail("credential reader attempted installation, prompting or network access")

    for name in ("setup_store", "prepare_installation", "commit_credential", "apply_installation"):
        monkeypatch.setattr(installation, name, forbidden)
    monkeypatch.setattr(installation.urllib.request, "urlopen", forbidden)
    monkeypatch.setattr("builtins.input", forbidden)
    return store


@pytest.mark.parametrize("explicit_store", [False, True])
def test_getsecret_prints_only_credential_without_writes(reader_store, monkeypatch, capsys, explicit_store):
    before = snapshot(reader_store.root)
    fetch = Mock(return_value=TOKEN)
    monkeypatch.setattr(installation, "fetch_secret", fetch)
    arguments = ["getsecret", "scout"]
    if explicit_store:
        monkeypatch.setenv("AGENT_STORE_DIR", str(reader_store.root / "unused"))
        arguments += ["--store", str(reader_store.root)]
    assert cli.main(arguments) == 0
    output = capsys.readouterr()
    assert output.out == TOKEN + "\n"
    assert output.err == ""
    fetch.assert_called_once()
    assert fetch.call_args.args[0]["entry"] == "folder/key with spaces;not-a-command"
    assert snapshot(reader_store.root) == before
    assert list(Path.home().iterdir()) == []


@pytest.mark.parametrize("selection", ["gopass", "custom"])
def test_getsecret_uses_agent_backend_not_runtime_default(reader_store, monkeypatch, capsys, selection):
    if selection == "gopass":
        definition = yapyon.merge(make_agent("minimax", "claude"), yapyon.parse(
            'agent:\n  secret<secret.gopass>:\n    entry: "shared/key"\n'))
        expected_name = "gopass"
    else:
        definition = yapyon.merge(make_agent("minimax", "claude"), yio.value_tree({
            "agent": {"secret": {
                "name": "custom_vault", "root": "separate", "entry": "shared/key",
                "probe": "custom-vault", "fetch": "custom-vault read shared/key",
                "store": "custom-vault write shared/key",
            }}}))
        expected_name = "custom_vault"
    reader_store.create("selected", definition)
    resolved = reader_store.load("selected")
    assert resolved["runtime"]["secret_backend"]["name"] == "pass"
    assert resolved["agent"]["secret"]["name"] == expected_name
    before = snapshot(reader_store.root)
    fetch = Mock(return_value=TOKEN)
    monkeypatch.setattr(installation, "fetch_secret", fetch)
    assert cli.main(["getsecret", "selected"]) == 0
    output = capsys.readouterr()
    assert output.out == TOKEN + "\n" and output.err == ""
    fetch.assert_called_once_with(resolved["agent"]["secret"])
    assert fetch.call_args.args[0]["entry"] == "shared/key"
    assert snapshot(reader_store.root) == before


def test_getsecret_without_credential_fails_without_fetch(reader_store, monkeypatch, capsys):
    reader_store.create("public", yapyon.merge(make_agent("ollama", "codex"),
                                               yapyon.parse("agent:\n  secret:= None\n")))
    fetch = Mock(side_effect=AssertionError("credential-free agent tried a credential fetch"))
    monkeypatch.setattr(installation, "fetch_secret", fetch)
    before = snapshot(reader_store.root)
    assert cli.main(["getsecret", "public"]) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert "no credential configured" in output.err
    fetch.assert_not_called()
    assert snapshot(reader_store.root) == before


@pytest.mark.parametrize("missing_store", [False, True])
def test_getsecret_unknown_agent_never_creates_store(reader_store, tmp_path, monkeypatch, capsys, missing_store):
    fetch = Mock()
    monkeypatch.setattr(installation, "fetch_secret", fetch)
    root = tmp_path / "missing" if missing_store else reader_store.root
    before = snapshot(root)
    assert cli.main(["getsecret", "unknown", "--store", str(root)]) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert "unknown agent" in output.err
    fetch.assert_not_called()
    assert snapshot(root) == before
    if missing_store:
        assert not root.exists()


@pytest.mark.parametrize("extra", [
    ["extra"], ["--create"], ["--update"], ["--remove"], ["--export", "out.cfg"], ["--setup"],
    ["--name", "new"], ["--path", "elsewhere"], ["--token", "missing"], ["--no-token"],
    ["--verify"], ["--no-wrapper"], ["--backend", "pass"], ["--secret-root", "other"],
    ["--keyless"], ["--list-backends"], ["--purge"], ["--resolve"], ["--non-interactive"],
])
def test_getsecret_rejects_conflicts_before_store_or_token_read(monkeypatch, capsys, extra):
    constructor = Mock(side_effect=AssertionError("invalid options constructed a store"))
    monkeypatch.setattr("persona_grata.store.AgentStore", constructor)
    monkeypatch.setattr(cli, "_read_token", Mock(side_effect=AssertionError("read token input")))
    assert cli.main(["getsecret", "scout", *extra]) == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert "error" in output.err
    constructor.assert_not_called()


@pytest.mark.parametrize("name", ["../escape", "bad-name", "9agent", "café", ""])
def test_getsecret_validates_name_before_store(monkeypatch, capsys, name):
    constructor = Mock(side_effect=AssertionError("invalid name constructed a store"))
    monkeypatch.setattr("persona_grata.store.AgentStore", constructor)
    assert cli.main(["getsecret", name]) == 1
    assert capsys.readouterr().out == ""
    constructor.assert_not_called()


@pytest.mark.parametrize("failure", ["missing", "exit", "empty", "unicode", "multiline", "timeout"])
def test_getsecret_backend_failures_have_no_secret_output(reader_store, monkeypatch, capsys, failure):
    monkeypatch.setattr(installation.shutil, "which", lambda name: None if failure == "missing" else "/fake/pass")

    def failed(argv, **kwargs):
        assert kwargs["stdin"] is subprocess.DEVNULL
        assert kwargs["stdout"] is subprocess.PIPE
        assert kwargs["stderr"] is subprocess.DEVNULL
        if failure == "timeout":
            raise subprocess.TimeoutExpired(argv, 120, output=TOKEN.encode(), stderr=TOKEN.encode())
        body = {"exit": TOKEN.encode(), "empty": b"", "unicode": b"\xff" + TOKEN.encode(),
                "multiline": (TOKEN + "\nsecond line").encode()}[failure]
        return subprocess.CompletedProcess(argv, 1 if failure == "exit" else 0, stdout=body)

    monkeypatch.setattr(installation.subprocess, "run", failed)
    before = snapshot(reader_store.root)
    assert cli.main(["getsecret", "scout"]) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert "Error:" in output.err
    assert TOKEN not in output.err
    assert "Traceback" not in output.err
    assert snapshot(reader_store.root) == before


def test_getsecret_interrupt_has_no_stdout(reader_store, monkeypatch, capsys):
    monkeypatch.setattr(installation, "fetch_secret", Mock(side_effect=KeyboardInterrupt))
    assert cli.main(["getsecret", "scout"]) == 130
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err == "Cancelled.\n"


@pytest.mark.parametrize("fail", [False, True])
def test_getsecret_real_subprocess_suppresses_manager_diagnostics(reader_store, tmp_path, fail):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    manager = bin_dir / "pass"
    manager.write_text('''#!/bin/sh
[ "$#" -eq 2 ] && [ "$1" = show ] && [ "$2" = "$EXPECTED_ENTRY" ] || exit 9
printf '%s\\n' "$FAKE_READER_TOKEN" >&2
printf '%s\\n' "$FAKE_READER_TOKEN"
exit "$FAKE_READER_EXIT"
''')
    manager.chmod(0o700)
    environment = {
        "HOME": str(Path.home()), "PATH": str(bin_dir) + os.pathsep + os.defpath,
        "AGENT_STORE_DIR": str(reader_store.root), "FAKE_READER_TOKEN": TOKEN,
        "EXPECTED_ENTRY": "folder/key with spaces;not-a-command",
        "FAKE_READER_EXIT": "7" if fail else "0",
    }
    before = snapshot(reader_store.root)
    result = subprocess.run([sys.executable, "-m", "persona_grata", "getsecret", "scout"],
                            env=environment, cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert result.returncode == (1 if fail else 0)
    assert result.stdout == ("" if fail else TOKEN + "\n")
    if fail:
        assert "Error:" in result.stderr
    else:
        # Only persona-grata's own progress markers reach stderr; the manager's
        # diagnostics (which printed the credential) stay suppressed.
        assert "Fetching key from" in result.stderr
        assert "Key fetched." in result.stderr
    assert TOKEN not in result.stderr
    assert snapshot(reader_store.root) == before
    assert list(Path.home().iterdir()) == []
