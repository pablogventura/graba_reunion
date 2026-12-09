"""Consulta de reuniones para el MCP. No habla con la red ni guarda estado."""
from __future__ import annotations

from pathlib import Path

from graba_reunion.paths import default_output_dir
from graba_reunion.scopes import SpeakerScope, load_scopes, resolve_filters
from graba_reunion.search import cache_path, embed_texts, parse_chunks, search_transcripts

MCP_HIT_LIMIT = 8
NO_FILTER_NOTE = "No se aplicó exclusión. La búsqueda cubre todas las reuniones."


def speaker_names(directory: Path) -> list[str]:
    names: set[str] = set()
    if not directory.is_dir():
        return []
    for path in sorted(directory.glob("*.txt")):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for chunk in parse_chunks(path, text):
            speaker = chunk.speaker.strip()
            if speaker:
                names.add(speaker)
    return sorted(names, key=lambda name: name.casefold())


def query_meetings(
    query: str,
    *,
    scope: str = "",
    include_speakers: list[str] | None = None,
    exclude_speakers: list[str] | None = None,
    directory: Path | None = None,
    scopes: dict[str, SpeakerScope] | None = None,
    embed=None,
    cache: Path | None = None,
) -> dict:
    cleaned = query.strip()
    if not cleaned:
        return {
            "error": "Falta la consulta.",
            "hits": [],
            "filter_applied": False,
            "note": "No se buscó.",
        }
    loaded = load_scopes() if scopes is None else scopes
    resolved = resolve_filters(
        scope=scope,
        include_speakers=include_speakers,
        exclude_speakers=exclude_speakers,
        scopes=loaded,
    )
    if isinstance(resolved, str):
        return {
            "error": resolved,
            "scopes": sorted(loaded),
            "hits": [],
            "filter_applied": False,
            "note": "No se buscó: el ámbito no existe.",
        }
    groups, excluded = resolved
    hits = search_transcripts(
        directory if directory is not None else default_output_dir(),
        cleaned,
        include_groups=groups,
        exclude_speakers=excluded,
        embed_texts=embed_texts if embed is None else embed,
        cache_path=cache_path() if cache is None else cache,
        limit=MCP_HIT_LIMIT,
    )
    return {
        "query": cleaned,
        "scope": scope.strip(),
        "include_groups": groups,
        "exclude_speakers": excluded,
        "filter_applied": bool(groups or excluded),
        "note": describe_filter(groups, excluded),
        "hits": [
            {
                "path": hit.path,
                "speaker": hit.speaker,
                "spoken_at": hit.spoken_at,
                "text": hit.text or hit.snippet,
                "score": hit.score,
            }
            for hit in hits
        ],
    }


def describe_filter(groups: list[list[str]], excluded: list[str]) -> str:
    if not groups and not excluded:
        return NO_FILTER_NOTE
    parts: list[str] = []
    if excluded:
        parts.append("Se excluyó: " + ", ".join(excluded) + ".")
    if groups:
        shown = ", ".join(name for group in groups for name in group)
        parts.append("Solo entran hablantes que coinciden con: " + shown + ".")
    return " ".join(parts)
