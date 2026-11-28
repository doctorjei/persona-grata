"""Per-backend setup interview policy and canonical GPG key selection."""

from types import SimpleNamespace

import pytest

from persona_grata import installation as inst
from persona_grata.backends import gopass, prs


USABLE = (
    "sec:u:255:22:KEY1:1700000000:::u:::scESC:::+::ed25519:::0:\n"
    "fpr:::::::::FP1:\n"
    "uid:u::::1700000000::HASH1::Agent One <one@example.com>::::::::::0:\n"
    "ssb:u:255:18:SUB1:1700000000::::::e:::+::cv25519::\n"
    "fpr:::::::::SUBFP1:\n"
)
USABLE_SECOND = (
    "sec:u:255:22:KEY2:1700000000:::u:::scESC:::+::ed25519:::0:\n"
    "fpr:::::::::FP2:\n"
    "uid:u::::1700000000::HASH2::Agent Two <two@example.com>::::::::::0:\n"
)
EXPIRED = (
    "sec:e:255:22:KEY3:1700000000:1700000001::e:::scESC:::+::ed25519:::0:\n"
    "fpr:::::::::FP3:\n"
    "uid:u::::1700000000::HASH3::Old <old@example.com>::::::::::0:\n"
)
NO_ENCRYPTION = (
    "sec:u:255:22:KEY4:1700000000:::u:::scSC:::+::ed25519:::0:\n"
    "fpr:::::::::FP4:\n"
    "uid:u::::1700000000::HASH4::Sign Only <sign@example.com>::::::::::0:\n"
)
DISABLED = (
    "sec:u:255:22:KEY5:1700000000:::u:::scESCD:::+::ed25519:::0:\n"
    "fpr:::::::::FP5:\n"
    "uid:u::::1700000000::HASH5::Disabled <disabled@example.com>::::::::::0:\n"
)


def _listing(monkeypatch, stdout):
    monkeypatch.setattr(inst.shutil, "which", lambda executable: "/bin/" + executable)
    monkeypatch.setattr(inst, "_run_manager",
                        lambda argv, what: SimpleNamespace(stdout=stdout, returncode=0))


def test_usable_secret_keys_requires_gpg(monkeypatch):
    monkeypatch.setattr(inst.shutil, "which", lambda executable: None)
    with pytest.raises(ValueError, match="gpg"):
        inst._usable_secret_keys()


def test_usable_secret_keys_filters_and_associates(monkeypatch):
    _listing(monkeypatch, USABLE + EXPIRED + NO_ENCRYPTION + DISABLED)
    assert inst._usable_secret_keys() == [("FP1", "Agent One <one@example.com>")]


def test_usable_secret_keys_keeps_usables_in_order(monkeypatch):
    _listing(monkeypatch, USABLE + EXPIRED + USABLE_SECOND)
    assert inst._usable_secret_keys() == [
        ("FP1", "Agent One <one@example.com>"),
        ("FP2", "Agent Two <two@example.com>"),
    ]


def test_run_interactive_inherits_stdio(monkeypatch):
    calls = []
    monkeypatch.setattr(inst.subprocess, "run",
                        lambda argv, **kwargs: calls.append((argv, kwargs))
                        or SimpleNamespace(returncode=0))
    inst._run_interactive(["gpg", "--generate-key"], "key generation")
    argv, kwargs = calls[0]
    assert argv == ["gpg", "--generate-key"]
    assert "capture_output" not in kwargs
    assert "stdout" not in kwargs and "stderr" not in kwargs
    assert "timeout" in kwargs


def test_run_interactive_reports_failure(monkeypatch):
    monkeypatch.setattr(inst.subprocess, "run",
                        lambda argv, **kwargs: SimpleNamespace(returncode=2))
    with pytest.raises(ValueError, match="exit 2"):
        inst._run_interactive(["prs", "init"], "prs init")


def test_key_source_generates_when_no_key_exists(monkeypatch, capsys):
    listings = iter([[], [("NEWFP", "New <new@example.com>")]])
    monkeypatch.setattr(inst, "_usable_secret_keys", lambda: next(listings))
    monkeypatch.setattr(inst, "_confirm", lambda question, default=False: True)
    ran = []
    monkeypatch.setattr(inst, "_run_interactive", lambda argv, what: ran.append(argv))
    assert inst._wizard_key_source("pass") == "NEWFP"
    assert ran == [["gpg", "--generate-key"]]
    assert "requires one" in capsys.readouterr().out


def test_key_source_declined_generation_fails(monkeypatch):
    monkeypatch.setattr(inst, "_usable_secret_keys", lambda: [])
    monkeypatch.setattr(inst, "_confirm", lambda question, default=False: False)
    monkeypatch.setattr(inst, "_run_interactive", lambda argv, what: pytest.fail("must not generate"))
    with pytest.raises(ValueError, match="required"):
        inst._wizard_key_source("pass")


def test_key_source_generation_must_produce_usable_key(monkeypatch):
    listings = iter([[], []])
    monkeypatch.setattr(inst, "_usable_secret_keys", lambda: next(listings))
    monkeypatch.setattr(inst, "_confirm", lambda question, default=False: True)
    monkeypatch.setattr(inst, "_run_interactive", lambda argv, what: None)
    with pytest.raises(ValueError, match="did not produce"):
        inst._wizard_key_source("pass")


def test_key_source_one_key_defaults_to_it(monkeypatch):
    monkeypatch.setattr(inst, "_usable_secret_keys",
                        lambda: [("FP1", "Agent One <one@example.com>")])
    monkeypatch.setattr("builtins.input", lambda question: "")
    assert inst._wizard_key_source("pass") == "FP1"


def test_key_source_chooses_among_several(monkeypatch):
    monkeypatch.setattr(inst, "_usable_secret_keys",
                        lambda: [("FP1", "Agent One <one@example.com>"),
                                 ("FP2", "Agent Two <two@example.com>")])
    monkeypatch.setattr("builtins.input", lambda question: "2")
    assert inst._wizard_key_source("gopass") == "FP2"


def test_key_source_can_create_with_existing_keys(monkeypatch):
    keys = [("FP1", "Agent One <one@example.com>")]
    listings = iter([keys, keys + [("FP2", "Agent Two <two@example.com>")]])
    monkeypatch.setattr(inst, "_usable_secret_keys", lambda: next(listings))
    monkeypatch.setattr("builtins.input", lambda question: "c")
    ran = []
    monkeypatch.setattr(inst, "_run_interactive", lambda argv, what: ran.append(argv))
    assert inst._wizard_key_source("pass") == "FP2"
    assert ran == [["gpg", "--generate-key"]]


def test_key_source_rejects_invalid_answer(monkeypatch):
    monkeypatch.setattr(inst, "_usable_secret_keys",
                        lambda: [("FP1", "Agent One <one@example.com>")])
    monkeypatch.setattr("builtins.input", lambda question: "x")
    with pytest.raises(ValueError, match="key number"):
        inst._wizard_key_source("pass")


def _ctx(**overrides):
    values = dict(ask=None, choose=None, key_source=None, run_manager=None,
                  run_interactive=None, usable_keys=None)
    values.update(overrides)
    return SimpleNamespace(**values)


def test_gopass_setup_offers_gpgcli_and_plain_but_not_age(monkeypatch):
    monkeypatch.setattr(gopass.shutil, "which", lambda executable: "/bin/" + executable)
    seen = []

    def choose(question, options, default):
        seen.append(options)
        return options["G"][1] if "encrypt" in question else options["F"][1]

    ran = []
    ctx = _ctx(choose=choose, key_source=lambda prog: "FP1",
               run_manager=lambda argv, what: ran.append(argv))
    gopass.setup(ctx)
    assert set(seen[0]) == {"G", "p"}
    assert "a" not in seen[0]
    assert ran == [["gopass", "init", "--crypto", "gpgcli", "--storage", "fs", "FP1"]]


def test_gopass_setup_plaintext_does_not_ask_for_a_key(monkeypatch, capsys):
    monkeypatch.setattr(gopass.shutil, "which",
                        lambda executable: None if executable == "gpg" else "/bin/" + executable)

    def choose(question, options, default):
        return options["F"][1]

    ran = []
    ctx = _ctx(choose=choose,
               key_source=lambda prog: pytest.fail("plaintext must not ask for a key"),
               run_manager=lambda argv, what: ran.append(argv))
    gopass.setup(ctx)
    assert ran == [["gopass", "init", "--crypto", "plain", "--storage", "fs"]]
    out = capsys.readouterr().out
    assert "install 'gpg' for encryption" in out
    assert "[a] age" not in out.lower()


def test_prs_setup_delegates_generate_without_keys():
    calls = []

    def fail(*args, **kwargs):
        raise AssertionError("PG must not ask a question")

    ctx = _ctx(ask=fail, key_source=fail,
               run_manager=lambda argv, what: calls.append(("manager", argv)),
               run_interactive=lambda argv, what: calls.append(("interactive", argv)),
               usable_keys=lambda: [])
    prs.setup(ctx)
    assert calls == [("manager", ["prs", "init"]),
                     ("interactive", ["prs", "recipients", "generate"])]


def test_prs_setup_delegates_add_with_keys():
    calls = []

    def fail(*args, **kwargs):
        raise AssertionError("PG must not ask a question")

    ctx = _ctx(ask=fail, key_source=fail,
               run_manager=lambda argv, what: calls.append(("manager", argv)),
               run_interactive=lambda argv, what: calls.append(("interactive", argv)),
               usable_keys=lambda: [("FP1", "Agent One <one@example.com>")])
    prs.setup(ctx)
    assert calls == [("manager", ["prs", "init"]),
                     ("interactive", ["prs", "recipients", "add", "--secret"])]
