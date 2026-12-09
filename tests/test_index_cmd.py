from __future__ import annotations

from pathlib import Path

from graba_reunion.cli import parse_args
from graba_reunion.commands.index_cmd import cmd_index
from graba_reunion.search import index_command


def test_index_command() -> None:
    assert index_command("graba-reunion", Path("reunion.txt")) == [
        "graba-reunion",
        "index",
        "reunion.txt",
    ]


def test_parse_index_and_skip_index(tmp_path: Path) -> None:
    listed = parse_args(["index", str(tmp_path / "reunion.txt")])
    assert listed.command == "index"
    assert listed.txt == tmp_path / "reunion.txt"
    skipped = parse_args(["--transcribe-only", str(tmp_path / "a.mp3"), "--skip-index"])
    assert skipped.skip_index is True
    assert skipped.transcribe_only == tmp_path / "a.mp3"


def test_cmd_index_reports_update(tmp_path: Path, monkeypatch, capsys) -> None:
    txt = tmp_path / "reunion.txt"
    txt.write_text("[Pablo]: entrega del laboratorio mañana\n", encoding="utf-8")
    monkeypatch.setattr(
        "graba_reunion.commands.index_cmd.index_transcript",
        lambda *_args, **_kwargs: True,
    )
    assert cmd_index(txt) == 0
    output = capsys.readouterr().out
    assert "Vectorizando reunion.txt" in output
    assert "entró al índice" in output


def test_cmd_index_missing_file(tmp_path: Path) -> None:
    assert cmd_index(tmp_path / "no.txt") == 1
