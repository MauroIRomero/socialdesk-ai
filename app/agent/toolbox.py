"""De dónde salen las tools del agente: locales (Día 10) o por MCP (Día 11).

En ambos casos save_plan es local: la aprobación humana vive en el host.
"""
from typing import TYPE_CHECKING, Callable

from app.agent import tools

if TYPE_CHECKING:  # el SDK de MCP solo hace falta si se usa el modo MCP
    from app.agent.mcp_client import McpTools


class LocalToolbox:
    declarations = tools.DECLARATIONS

    def call(self, name: str, args: dict, approve: Callable) -> dict:
        return tools.dispatch(name, args, approve)


class McpToolbox:
    def __init__(self, mcp: "McpTools"):
        self._mcp = mcp
        save = next(d for d in tools.DECLARATIONS if d["name"] == "save_plan")
        self.declarations = mcp.declarations + [save]

    def call(self, name: str, args: dict, approve: Callable) -> dict:
        if name == "save_plan":
            return tools.dispatch(name, args, approve)
        return self._mcp.call(name, args)
