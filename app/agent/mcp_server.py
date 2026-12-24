"""Servidor MCP con las tools de LECTURA del agente (stdio).

save_plan NO se expone acá: escribe en disco y necesita la aprobación de una persona,
y esa decisión pertenece al host (el agente), no al servidor.
Ojo: en stdio, stdout es el canal del protocolo. Nada de print() en este proceso.
"""
from mcp.server.fastmcp import FastMCP

from app.agent import tools

mcp = FastMCP("socialdesk-deps")


@mcp.tool()
def list_dependencies(project: str) -> dict:
    """Lista las dependencias y devDependencies del package.json de un proyecto (por ejemplo legacy_a)."""
    return tools.list_dependencies(project)


@mcp.tool()
def latest_version(package: str) -> dict:
    """Devuelve la última versión publicada de un paquete en el registry público de npm."""
    return tools.latest_version(package)


@mcp.tool()
def check_version(package: str, version: str) -> dict:
    """Confirma si una versión exacta (X.Y.Z, por ejemplo 18.3.1) de un paquete existe en npm."""
    return tools.check_version(package, version)


@mcp.tool()
def search_docs(query: str) -> dict:
    """Busca en la documentación indexada (React y Storybook). Escribí la consulta en inglés."""
    return tools.search_docs(query)


if __name__ == "__main__":
    mcp.run(transport="stdio")
