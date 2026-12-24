import asyncio

from app.agent import mcp_server
from app.agent.mcp_client import McpTools, to_declaration
from app.agent.toolbox import McpToolbox

READ_TOOLS = {"list_dependencies", "latest_version", "check_version", "search_docs"}


def test_server_exposes_only_read_tools():
    names = {t.name for t in asyncio.run(mcp_server.mcp.list_tools())}
    assert names == READ_TOOLS
    assert "save_plan" not in names  # escribe en disco: requiere aprobación del host


def test_to_declaration_converts_json_schema():
    tool = asyncio.run(mcp_server.mcp.list_tools())[0]
    d = to_declaration(tool)
    assert d["name"] == tool.name
    assert d["parameters"]["type"] == "OBJECT"
    assert all(p["type"] == "STRING" for p in d["parameters"]["properties"].values())
    assert "title" not in d["parameters"]


def test_roundtrip_through_a_real_server_process():
    with McpTools() as m:
        assert {d["name"] for d in m.declarations} == READ_TOOLS
        assert m.call("list_dependencies", {"project": "legacy_a"})["name"] == "legacy-a"
        assert "error" in m.call("list_dependencies", {"project": "../../.env"})
        assert "error" in m.call("herramienta_inexistente", {})
        box = McpToolbox(m)
        assert {d["name"] for d in box.declarations} == READ_TOOLS | {"save_plan"}
