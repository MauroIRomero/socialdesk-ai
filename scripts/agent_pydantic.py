import json
import sys
import time
from dataclasses import dataclass
from typing import Callable

from pydantic_ai import Agent, RunContext
from pydantic_ai.exceptions import UsageLimitExceeded
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider
from pydantic_ai.usage import UsageLimits

from app.agent import tools
from app.agent.loop import (
    MAX_INFRA_FAILURES, MAX_STEPS, MAX_TOKENS, SYSTEM, Run,
    _infra_failures_in_a_row, _unbacked, unsourced_urls, unverified_targets,
)
from app.config import get_settings


class DependencyDown(Exception):
    """Corte de circuito: el registry falló varias veces seguidas."""


@dataclass
class Deps:
    run: Run
    approve: Callable


agent = Agent(instructions=SYSTEM, deps_type=Deps)


def _model() -> GoogleModel:
    s = get_settings()
    return GoogleModel(s.llm_model, provider=GoogleProvider(api_key=s.gemini_api_key))


def _run(ctx: RunContext[Deps], name: str, args: dict, fn):
    """Ejecuta la tool, la registra en el trace y aplica el corte de circuito."""
    run = ctx.deps.run
    t0 = time.perf_counter()
    result = fn()
    run.trace.append({
        "step": ctx.run_step,  # a comprobar: nombre del atributo en tu versión
        "tool": name, "args": args, "result": result,
        "ms": round((time.perf_counter() - t0) * 1000),
    })
    run.steps = ctx.usage.requests  # a comprobar
    run.tokens = ctx.usage.total_tokens  # a comprobar
    if _infra_failures_in_a_row(run) >= MAX_INFRA_FAILURES:
        raise DependencyDown()
    return result


@agent.tool
def list_dependencies(ctx: RunContext[Deps], project: str) -> dict:
    """Lista las dependencias y devDependencies del package.json de un proyecto."""
    return _run(ctx, "list_dependencies", {"project": project},
                lambda: tools.list_dependencies(project))


@agent.tool
def latest_version(ctx: RunContext[Deps], package: str) -> dict:
    """Devuelve la última versión publicada de un paquete en el registry público de npm."""
    return _run(ctx, "latest_version", {"package": package},
                lambda: tools.latest_version(package))


@agent.tool
def check_version(ctx: RunContext[Deps], package: str, version: str) -> dict:
    """Confirma si una versión exacta (X.Y.Z) de un paquete existe en el registry público de npm."""
    return _run(ctx, "check_version", {"package": package, "version": version},
                lambda: tools.check_version(package, version))


@agent.tool
def search_docs(ctx: RunContext[Deps], query: str) -> dict:
    """Busca en la documentación indexada (React y Storybook). Escribí la consulta en inglés."""
    return _run(ctx, "search_docs", {"query": query}, lambda: tools.search_docs(query))


@agent.tool
def save_plan(ctx: RunContext[Deps], plan: tools.Plan) -> dict:
    """Propone el plan final de migración para que lo apruebe una persona. Llamala una sola vez."""
    run = ctx.deps.run
    args = {"plan": plan.model_dump()}

    def go() -> dict:
        pending = _unbacked(run, args["plan"])
        if pending:
            return {"error": "version_no_respaldada", "paquetes": pending,
                    "hint": "confirmá cada target con check_version o usá latest_version"}
        return tools.save_plan(args["plan"], ctx.deps.approve)

    result = _run(ctx, "save_plan", args, go)
    if "saved" in result:
        run.outcome = "plan_guardado" if result["saved"] else "plan_rechazado"
        run.plan = args["plan"]
    return result


def run_pydantic(project: str, approve: Callable) -> Run:
    run = Run(project=project)
    try:
        result = agent.run_sync(
            f"Prepará el plan de migración del proyecto '{project}'.",
            model=_model(),
            deps=Deps(run=run, approve=approve),
            usage_limits=UsageLimits(request_limit=MAX_STEPS, total_tokens_limit=MAX_TOKENS),
        )
    except DependencyDown:  # a comprobar: que la excepción llegue sin envolver
        run.outcome = "falla_de_dependencia"
    except UsageLimitExceeded as e:
        run.outcome = "limite_de_pasos" if "request_limit" in str(e) else "limite_de_tokens"
    else:
        usage = result.usage()
        run.steps, run.tokens = usage.requests, usage.total_tokens
        if not run.outcome:
            run.outcome = "respuesta_sin_plan"
            run.final_text = str(result.output)
    return run


def ask_user(plan) -> bool:
    print("\n=== PLAN PROPUESTO ===")
    print(plan.model_dump_json(indent=2))
    gap = tools.uncovered(plan)
    if gap:
        print(f"\n⚠ Paquetes del proyecto que el plan NO cubre: {gap}")
    return input("¿Aprobás guardar este plan? [s/N] ").strip().lower() == "s"


if __name__ == "__main__":
    run = run_pydantic(sys.argv[1], ask_user)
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