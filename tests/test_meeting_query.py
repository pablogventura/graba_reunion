from __future__ import annotations

from pathlib import Path

from graba_reunion.meeting_query import NO_FILTER_NOTE, query_meetings, speaker_names
from graba_reunion.scopes import SpeakerScope


def _write(directory: Path, name: str, body: str) -> None:
    (directory / name).write_text(body, encoding="utf-8")


def _fake_embed(texts: list[str]) -> list[list[float]]:
    return [[1.0, 0.0] if "laboratorio" in text.casefold() else [0.0, 1.0] for text in texts]


def _transcript() -> str:
    return (
        "[Pablo]: entrega del laboratorio mañana\n"
        "[Psicóloga]: el laboratorio personal de la semana\n"
    )


def test_speaker_names(tmp_path: Path) -> None:
    _write(tmp_path, "a.txt", _transcript())
    assert speaker_names(tmp_path) == ["Pablo", "Psicóloga"]


def test_query_without_filter_covers_everyone(tmp_path: Path) -> None:
    _write(tmp_path, "a.txt", _transcript())
    result = query_meetings(
        "laboratorio",
        directory=tmp_path,
        scopes={},
        embed=_fake_embed,
        cache=tmp_path / "cache.json",
    )
    assert result["filter_applied"] is False
    assert result["note"] == NO_FILTER_NOTE
    assert {hit["speaker"] for hit in result["hits"]} == {"Pablo", "Psicóloga"}
    assert "laboratorio" in result["hits"][0]["text"]


def test_query_scope_excludes_speaker(tmp_path: Path) -> None:
    _write(tmp_path, "a.txt", _transcript())
    result = query_meetings(
        "laboratorio",
        scope="dpec",
        directory=tmp_path,
        scopes={"dpec": SpeakerScope(include=(), exclude=("Psicóloga",))},
        embed=_fake_embed,
        cache=tmp_path / "cache.json",
    )
    assert result["filter_applied"] is True
    assert result["exclude_speakers"] == ["Psicóloga"]
    assert [hit["speaker"] for hit in result["hits"]] == ["Pablo"]
    assert "Se excluyó: Psicóloga." in result["note"]


def test_query_unknown_scope_does_not_search(tmp_path: Path) -> None:
    _write(tmp_path, "a.txt", _transcript())
    result = query_meetings(
        "laboratorio",
        scope="no-esta",
        directory=tmp_path,
        scopes={},
        embed=_fake_embed,
        cache=tmp_path / "cache.json",
    )
    assert result["hits"] == []
    assert "no-esta" in result["error"]
    assert not (tmp_path / "cache.json").exists()


def test_query_requires_text() -> None:
    result = query_meetings("  ", scopes={}, embed=_fake_embed, directory=Path("/tmp"))
    assert result["hits"] == []
    assert result["error"] == "Falta la consulta."
