"""Servidor MCP por stdio. Cada llamada trae su propio filtro de hablantes."""
from __future__ import annotations

import sys

from graba_reunion.meeting_query import query_meetings, speaker_names
from graba_reunion.paths import default_output_dir
from graba_reunion.scopes import load_scopes

INSTRUCTIONS = (
    "Buscás en transcripciones locales de reuniones. No uses la red para esto. "
    "Cada resultado trae hablante, hora, archivo y el texto del tramo. "
    "Si la pregunta es de un contexto (DPEC, trabajo, personal), pasá scope o "
    "exclude_speakers. No tomes como base algo dicho por un hablante excluido. "
    "Citá hablante y reunión. Si el contexto es ambiguo, preguntá antes de mezclar "
    "charlas distintas. Sin filtro, la búsqueda cubre todas las reuniones: decilo "
    "en la respuesta. No hay estado entre llamadas: el filtro va en cada "
    "search_meetings."
)


def _server_class():
    try:
        from mcp.server.mcpserver import MCPServer
    except ImportError:
        MCPServer = None
    if MCPServer is not None:
        return MCPServer
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError:
        print(
            "Falta el paquete mcp. Reinstalá con: bash scripts/pipx-install.sh",
            file=sys.stderr,
        )
        raise SystemExit(1) from None
    return FastMCP


def build_server():
    server_cls = _server_class()
    server = server_cls("graba-reunion", instructions=INSTRUCTIONS)

    @server.tool()
    def list_speakers() -> dict:
        """Lista los hablantes distintos que aparecen en las transcripciones."""
        return {"speakers": speaker_names(default_output_dir())}

    @server.tool()
    def list_scopes() -> dict:
        """Lista los ámbitos guardados, con a quién incluyen y a quién excluyen."""
        scopes = load_scopes()
        return {
            "scopes": {
                name: {"include": list(scope.include), "exclude": list(scope.exclude)}
                for name, scope in scopes.items()
            }
        }

    @server.tool()
    def search_meetings(
        query: str,
        scope: str = "",
        include_speakers: list[str] | None = None,
        exclude_speakers: list[str] | None = None,
    ) -> dict:
        """Busca un tema en las reuniones.

        Sin scope ni hablantes, cubre todas las transcripciones.
        scope: ámbito guardado con `graba-reunion scope`.
        include_speakers: limita a estos hablantes, además del ámbito.
        exclude_speakers: estos hablantes no entran, aunque el ámbito los incluya.
        """
        return query_meetings(
            query,
            scope=scope,
            include_speakers=include_speakers,
            exclude_speakers=exclude_speakers,
        )

    return server


def entrypoint() -> None:
    build_server().run(transport="stdio")
