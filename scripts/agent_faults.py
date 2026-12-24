"""Corre el agente con una falla provocada en el registry.
Uso: uv run python -m scripts.agent_faults {caida|lenta|intermitente} legacy_a
"""
import sys
import time

import httpx

from app.agent import tools
from app.agent.loop import run_agent, unverified_targets
from app.agent.tools import Plan, uncovered

scenario, project = sys.argv[1], sys.argv[2]
real_get = tools._http.get
calls = {"n": 0}


def caida(url, **kw):
    raise httpx.ConnectError("falla provocada: registry caído")


def lenta(url, **kw):
    time.sleep(3)
    return real_get(url, **kw)


def intermitente(url, **kw):
    calls["n"] += 1
    if calls["n"] % 3 != 0:
        raise httpx.ReadTimeout("falla provocada: timeout")
    return real_get(url, **kw)


tools._http.get = {"caida": caida, "lenta": lenta, "intermitente": intermitente}[scenario]
t0 = time.perf_counter()
run = run_agent(project, approve=lambda p: False)  # nunca guarda
errs = [t["result"]["error"] for t in run.trace if "error" in t["result"]]
print(f"escenario: {scenario} | resultado: {run.outcome} | pasos: {run.steps} | "
      f"tool calls: {len(run.trace)} | tokens: {run.tokens} | {round(time.perf_counter() - t0)} s")
print(f"tools con error: {len(errs)} {sorted(set(errs))}")
print(f"versiones no respaldadas: {unverified_targets(run)}")
if run.plan:
    print("plan:", [(i['package'], i['target']) for i in run.plan['items']])
    print("sin cubrir:", uncovered(Plan.model_validate(run.plan)))
if run.final_text:
    print("texto final:", run.final_text[:400])