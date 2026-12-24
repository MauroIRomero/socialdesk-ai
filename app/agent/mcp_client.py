"""Cliente MCP síncrono para el bucle del agente.

El SDK es asíncrono y el bucle es síncrono: una sesión stdio vive en un hilo con su propio
event loop y el bucle la usa con call(). Un solo proceso servidor por corrida.
"""
import asyncio
import json
import sys
import threading

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.agent.tools import ROOT


def to_declaration(tool) -> dict:
    """Convierte una tool de MCP (JSON Schema) en la declaración que espera Gemini."""
    return {"name": tool.name, "description": tool.description or "",
            "parameters": _schema(tool.inputSchema)}


def _schema(js: dict) -> dict:
    out = {"type": str(js.get("type", "string")).upper()}
    for key in ("description", "enum", "required"):
        if key in js:
            out[key] = js[key]
    if "properties" in js:
        out["properties"] = {k: _schema(v) for k, v in js["properties"].items()}
    if "items" in js:
        out["items"] = _schema(js["items"])
    return out


class McpTools:
    def __init__(self, module: str = "app.agent.mcp_server", startup_timeout: float = 90):
        self._module = module
        self._timeout = startup_timeout
        self._loop = asyncio.new_event_loop()
        self._ready = threading.Event()
        self._stop: asyncio.Event | None = None
        self._session: ClientSession | None = None
        self._error: Exception | None = None
        self.declarations: list[dict] = []
        self._thread = threading.Thread(target=self._run, daemon=True)

    def __enter__(self) -> "McpTools":
        self._thread.start()
        if not self._ready.wait(self._timeout):
            raise RuntimeError("el servidor MCP no arrancó a tiempo")
        if self._error:
            raise RuntimeError(f"no se pudo iniciar el servidor MCP: {self._error!r}")
        return self

    def __exit__(self, *exc) -> None:
        if self._stop is not None:
            self._loop.call_soon_threadsafe(self._stop.set)
        self._thread.join(timeout=15)

    def _run(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.run_until_complete(self._main())

    async def _main(self) -> None:
        self._stop = asyncio.Event()
        params = StdioServerParameters(command=sys.executable, args=["-m", self._module], cwd=str(ROOT))
        try:
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    self._session = session
                    listed = await session.list_tools()
                    self.declarations = [to_declaration(t) for t in listed.tools]
                    self._ready.set()
                    await self._stop.wait()
        except Exception as e:  # el arranque falló o el servidor murió
            self._error = e
            self._ready.set()

    def call(self, name: str, args: dict, timeout: float = 60) -> dict:
        if self._session is None:
            return {"error": "mcp_no_disponible"}
        fut = asyncio.run_coroutine_threadsafe(self._session.call_tool(name, args), self._loop)
        try:
            res = fut.result(timeout=timeout)
        except Exception as e:
            return {"error": f"mcp_error: {type(e).__name__}"}
        text = "".join(b.text for b in res.content if getattr(b, "type", "") == "text")
        if res.isError:
            return {"error": text[:200] or "error_de_la_tool"}
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return {"error": "respuesta_no_json", "raw": text[:200]}
        if isinstance(data, dict) and set(data) == {"result"}:
            data = data["result"]
        return data
