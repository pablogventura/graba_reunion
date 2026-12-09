"""Suma un .txt al índice de búsqueda."""
from __future__ import annotations

import sys
from pathlib import Path

from graba_reunion.search import cache_path, embed_texts, index_transcript


def cmd_index(txt: Path) -> int:
    resolved = txt.expanduser().resolve()
    if not resolved.is_file():
        print(f"No existe el TXT: {resolved}", file=sys.stderr)
        return 1
    print(f"Vectorizando {resolved.name}", flush=True)
    try:
        updated = index_transcript(resolved, embed_texts=embed_texts, cache_path=cache_path())
    except Exception as error:
        print(f"No se pudo vectorizar: {error}", file=sys.stderr)
        return 1
    if updated:
        print("La transcripción entró al índice.")
    else:
        print("El índice ya tenía esta transcripción.")
    return 0
