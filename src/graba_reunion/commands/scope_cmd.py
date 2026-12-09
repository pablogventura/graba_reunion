"""Comando scope: ámbitos de hablantes en la config local."""
from __future__ import annotations

import sys
from pathlib import Path

from graba_reunion.meeting_query import speaker_names
from graba_reunion.scopes import delete_scope, load_scopes, set_scope


def cmd_scope(
    action: str,
    *,
    name: str = "",
    include: list[str] | None = None,
    exclude: list[str] | None = None,
    output_dir: Path | None = None,
) -> int:
    if action == "list":
        return _list_scopes()
    if action == "speakers":
        if output_dir is None:
            print("Falta el directorio de transcripciones.", file=sys.stderr)
            return 2
        return _list_speakers(output_dir)
    if action == "set":
        return _set_scope(name, include=include, exclude=exclude)
    if action == "delete":
        return _delete_scope(name)
    print(f"Comando de ámbito desconocido: {action}", file=sys.stderr)
    return 2


def _list_scopes() -> int:
    scopes = load_scopes()
    if not scopes:
        print("No hay ámbitos.")
        return 0
    for name, scope in scopes.items():
        included = ", ".join(scope.include) if scope.include else "(cualquiera)"
        excluded = ", ".join(scope.exclude) if scope.exclude else "(nadie)"
        print(name)
        print(f"  incluye: {included}")
        print(f"  excluye: {excluded}")
    return 0


def _list_speakers(directory: Path) -> int:
    names = speaker_names(directory)
    if not names:
        print("No hay hablantes en las transcripciones.")
        return 0
    for name in names:
        print(name)
    return 0


def _set_scope(name: str, *, include: list[str] | None, exclude: list[str] | None) -> int:
    if include is None and exclude is None:
        print("Indicá --include o --exclude.", file=sys.stderr)
        return 2
    try:
        scope = set_scope(name, include=include, exclude=exclude)
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 2
    included = list(scope.include) or "(cualquiera)"
    excluded = list(scope.exclude) or "(nadie)"
    print(f"Ámbito {name.strip()}: incluye {included}; excluye {excluded}.")
    return 0


def _delete_scope(name: str) -> int:
    if not delete_scope(name):
        print(f"No existe el ámbito '{name}'.", file=sys.stderr)
        return 1
    print(f"Se borró el ámbito {name}.")
    return 0
