"""Ámbitos de hablantes para la búsqueda y el MCP. Viven fuera del repo."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from graba_reunion.config import config_dir
from graba_reunion.search import fold_speaker


@dataclass(frozen=True)
class SpeakerScope:
    include: tuple[str, ...]
    exclude: tuple[str, ...]


def scopes_path() -> Path:
    return config_dir() / "scopes.json"


def load_scopes(path: Path | None = None) -> dict[str, SpeakerScope]:
    file = path or scopes_path()
    if not file.is_file():
        return {}
    try:
        payload = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(payload, dict):
        return {}
    scopes: dict[str, SpeakerScope] = {}
    for name, raw in payload.items():
        if not isinstance(name, str) or not isinstance(raw, dict):
            continue
        cleaned = name.strip()
        if not cleaned:
            continue
        scopes[cleaned] = SpeakerScope(
            include=tuple(_clean_names(_as_str_list(raw.get("include")))),
            exclude=tuple(_clean_names(_as_str_list(raw.get("exclude")))),
        )
    return scopes


def save_scopes(scopes: dict[str, SpeakerScope], path: Path | None = None) -> None:
    file = path or scopes_path()
    payload = {
        name: {"include": list(scope.include), "exclude": list(scope.exclude)}
        for name, scope in scopes.items()
    }
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def find_scope(scopes: dict[str, SpeakerScope], name: str) -> tuple[str, SpeakerScope] | None:
    folded = name.casefold().strip()
    if not folded:
        return None
    for key, scope in scopes.items():
        if key.casefold() == folded:
            return key, scope
    return None


def set_scope(
    name: str,
    *,
    include: list[str] | None = None,
    exclude: list[str] | None = None,
    path: Path | None = None,
) -> SpeakerScope:
    cleaned = name.strip()
    if not cleaned:
        raise ValueError("El ámbito necesita un nombre.")
    scopes = load_scopes(path)
    found = find_scope(scopes, cleaned)
    current = found[1] if found else SpeakerScope((), ())
    if found and found[0] != cleaned:
        del scopes[found[0]]
    updated = SpeakerScope(
        include=tuple(_clean_names(include)) if include is not None else current.include,
        exclude=tuple(_clean_names(exclude)) if exclude is not None else current.exclude,
    )
    scopes[cleaned] = updated
    save_scopes(scopes, path)
    return updated


def delete_scope(name: str, path: Path | None = None) -> bool:
    scopes = load_scopes(path)
    found = find_scope(scopes, name)
    if found is None:
        return False
    del scopes[found[0]]
    save_scopes(scopes, path)
    return True


def resolve_filters(
    *,
    scope: str,
    include_speakers: list[str] | None,
    exclude_speakers: list[str] | None,
    scopes: dict[str, SpeakerScope],
) -> tuple[list[list[str]], list[str]] | str:
    """Une el ámbito con los filtros de la llamada. Si el ámbito no existe, devuelve el error."""
    groups: list[list[str]] = []
    excluded: list[str] = []
    cleaned_scope = scope.strip()
    if cleaned_scope:
        found = find_scope(scopes, cleaned_scope)
        if found is None:
            return f"No existe el ámbito '{cleaned_scope}'."
        chosen = found[1]
        if chosen.include:
            groups.append(list(chosen.include))
        excluded.extend(chosen.exclude)
    direct = _clean_names(include_speakers or [])
    if direct:
        groups.append(direct)
    excluded.extend(_clean_names(exclude_speakers or []))
    return groups, _dedupe(excluded)


def _as_str_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def _clean_names(names: list[str]) -> list[str]:
    return _dedupe(item.strip() for item in names if item and item.strip())


def _dedupe(names) -> list[str]:
    cleaned: list[str] = []
    seen: set[str] = set()
    for name in names:
        key = fold_speaker(name)
        if not key or key in seen:
            continue
        seen.add(key)
        cleaned.append(name)
    return cleaned
