# scripts/spike_caida.py
import httpx

from app.agent import tools
from scripts.agent_pydantic import run_pydantic


def boom(*a, **k):
    raise httpx.ConnectError("caída simulada")


tools._http.get = boom
tools.RETRY_PAUSE = 0
run = run_pydantic("legacy_a", lambda p: False)
print(run.outcome, "| pasos:", run.steps, "| tool calls:", len(run.trace), "| tokens:", run.tokens)