import json
import sys

from app.agent.loop import run_agent, unsourced_urls, unverified_targets
from app.agent.tools import uncovered

def ask_user(plan) -> bool:
    print("\n=== PLAN PROPUESTO ===")
    print(plan.model_dump_json(indent=2))
    gap = uncovered(plan)
    if gap:
        print(f"\n⚠ Paquetes del proyecto que el plan NO cubre: {gap}")
    return input("¿Aprobás guardar este plan? [s/N] ").strip().lower() == "s"


def execute(project: str, use_mcp: bool):
    if not use_mcp:
        return run_agent(project, approve=ask_user)
    from app.agent.mcp_client import McpTools
    from app.agent.toolbox import McpToolbox
    with McpTools() as mcp:
        return run_agent(project, approve=ask_user, toolbox=McpToolbox(mcp))


args = [a for a in sys.argv[1:] if a != "--mcp"]
use_mcp = "--mcp" in sys.argv[1:]
run = execute(args[0], use_mcp)
print(f"modo: {'MCP' if use_mcp else 'tools locales'}")
for t in run.trace:
    tiempo = "incluye tu espera" if t["tool"] == "save_plan" else f"{t['ms']} ms"
    print(f"[paso {t['step']}] {t['tool']}({json.dumps(t['args'], ensure_ascii=False)[:120]}) "
          f"-> {json.dumps(t['result'], ensure_ascii=False)[:160]}  ({tiempo})")
print(f"\nresultado: {run.outcome} | pasos: {run.steps} | tool calls: {len(run.trace)} "
      f"| tokens: {run.tokens}")
print(f"versiones no respaldadas por la tool: {unverified_targets(run)}")
print(f"URLs sin respaldo en las tools: {unsourced_urls(run)}")
if run.final_text:
    print("texto final del modelo:", run.final_text)
