from __future__ import annotations

from pathlib import Path

from graba_reunion.cli import parse_args
from graba_reunion.commands.scope_cmd import cmd_scope
from graba_reunion.scopes import SpeakerScope, load_scopes, resolve_filters, set_scope


def test_set_scope_keeps_the_other_list(tmp_path: Path) -> None:
    path = tmp_path / "scopes.json"
    set_scope("dpec", include=["Pablo"], path=path)
    set_scope("dpec", exclude=["Psicóloga", "psicologa"], path=path)
    scope = load_scopes(path)["dpec"]
    assert scope.include == ("Pablo",)
    assert scope.exclude == ("Psicóloga",)


def test_resolve_unknown_scope_and_exclude_wins() -> None:
    scopes = {"dpec": SpeakerScope(include=("Pablo", "Psicóloga"), exclude=())}
    missing = resolve_filters(
        scope="otro",
        include_speakers=None,
        exclude_speakers=None,
        scopes=scopes,
    )
    assert missing == "No existe el ámbito 'otro'."
    resolved = resolve_filters(
        scope="dpec",
        include_speakers=["Pablo"],
        exclude_speakers=["psicologa"],
        scopes=scopes,
    )
    assert resolved == ([["Pablo", "Psicóloga"], ["Pablo"]], ["psicologa"])


def test_cmd_scope_set_list_delete(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        "graba_reunion.scopes.scopes_path",
        lambda: tmp_path / "scopes.json",
    )
    created = parse_args(["scope", "set", "dpec", "--exclude", "Psicóloga"])
    assert cmd_scope(
        created.scope_command,
        name=created.name,
        include=created.include,
        exclude=created.exclude,
    ) == 0
    listed = parse_args(["scope", "list"])
    assert cmd_scope(listed.scope_command) == 0
    output = capsys.readouterr().out
    assert "dpec" in output
    assert "Psicóloga" in output
    removed = parse_args(["scope", "delete", "dpec"])
    assert cmd_scope(removed.scope_command, name=removed.name) == 0
    assert load_scopes(tmp_path / "scopes.json") == {}
