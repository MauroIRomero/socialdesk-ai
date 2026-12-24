import json
import re
import time
from pathlib import Path
from typing import Callable, Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.config import get_settings
from app.rag.retrieve import retrieve_with_best

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "data" / "agent" / "fixtures"
PLANS_DIR = ROOT / "data" / "agent" / "plans"
NPM_NAME = re.compile(r"^(@[a-z0-9._-]+/)?[a-z0-9._-]+$")
VERSION = re.compile(r"^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$")
RETRY_PAUSE = 0.5

_http = httpx.Client(
    timeout=httpx.Timeout(10.0, connect=10.0),
    transport=httpx.HTTPTransport(local_address="0.0.0.0"),  # fuerza IPv4
)


class PlanItem(BaseModel):
    package: str
    current: str
    target: str
    action: Literal["upgrade", "replace", "remove"]
    reason: str
    doc_urls: list[str] = []


class Plan(BaseModel):
    project: str
    items: list[PlanItem] = Field(min_length=1)

def _npm_get(url: str):
    """GET con un único reintento ante fallas transitorias (error de red o 5xx)."""
    try:
        r = _http.get(url)
        if r.status_code < 500:
            return r
    except httpx.HTTPError:
        pass
    time.sleep(RETRY_PAUSE)
    return _http.get(url)  # si vuelve a fallar, la excepción sube al llamador

def list_dependencies(project: str) -> dict:
    path = (FIXTURES / project / "package.json").resolve()
    if not path.is_relative_to(FIXTURES.resolve()) or not path.is_file():
        return {"error": f"proyecto desconocido: {project!r}"}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {
        "name": data.get("name"),
        "descripcion_no_confiable": str(data.get("description", ""))[:500],
        "dependencies": data.get("dependencies", {}),
        "devDependencies": data.get("devDependencies", {}),
    }


def latest_version(package: str) -> dict:
    if not NPM_NAME.match(package):
        return {"error": f"nombre de paquete inválido: {package!r}"}
    url = "https://registry.npmjs.org/" + package.replace("/", "%2F") + "/latest"
    try:
        r = _npm_get(url)
    except httpx.HTTPError:
        return {"error": "registry_no_disponible"}
    if r.status_code == 404:
        return {"error": "paquete_no_encontrado", "package": package}
    if r.status_code != 200:
        return {"error": f"registry_http_{r.status_code}"}
    data = r.json()
    out = {"package": package, "latest": data.get("version")}
    if data.get("deprecated"):
        out["deprecated"] = str(data["deprecated"])[:200]
    return out


def check_version(package: str, version: str) -> dict:
    if not NPM_NAME.match(package):
        return {"error": f"nombre de paquete inválido: {package!r}"}
    if not VERSION.match(version):
        return {"error": f"versión inválida (se espera X.Y.Z exacta): {version!r}"}
    url = "https://registry.npmjs.org/" + package.replace("/", "%2F") + "/" + version
    try:
        r = _npm_get(url)
    except httpx.HTTPError:
        return {"error": "registry_no_disponible"}
    if r.status_code == 404:
        return {"package": package, "version": version, "exists": False}
    if r.status_code != 200:
        return {"error": f"registry_http_{r.status_code}"}
    out = {"package": package, "version": version, "exists": True}
    if r.json().get("deprecated"):
        out["deprecated"] = str(r.json()["deprecated"])[:200]
    return out


def search_docs(query: str) -> dict:
    hits, best = retrieve_with_best(query, k=4)
    if not hits or best is None or best > get_settings().rag_max_distance:
        return {"results": [], "note": "sin evidencia en la documentación indexada"}
    return {"results": [
        {"url": h.url, "title": h.title, "heading": h.heading, "snippet": h.text[:400]}
        for h in hits
    ]}

def _check_plan(p: Plan) -> list[str]:
    deps = list_dependencies(p.project)
    if "error" in deps:
        return [deps["error"]]
    real = {**deps["dependencies"], **deps["devDependencies"]}
    problems = []
    for it in p.items:
        if real.get(it.package) != it.current:
            problems.append(f"{it.package}: current={it.current!r}, pero el package.json tiene {real.get(it.package)!r}")
        if it.action == "replace" and (it.target[:1].isdigit() or not NPM_NAME.match(it.target)):
            problems.append(f"{it.package}: en replace, target debe ser el nombre del paquete nuevo, no {it.target!r}")
        if it.action == "upgrade" and it.target.lstrip("^~") == it.current:
            problems.append(f"{it.package}: upgrade sin cambio (target igual a current); omitilo del plan")
        if it.action == "replace" and it.target == it.package:
            problems.append(f"{it.package}: replace por el mismo paquete")
    return problems

def save_plan(plan: dict, approve: Callable[[Plan], bool]) -> dict:
    try:
        p = Plan.model_validate(plan)
    except ValidationError as e:
        return {"error": "plan_invalido", "detail": str(e)[:300]}
    problems = _check_plan(p)
    if problems:
        return {"error": "plan_inconsistente", "detail": problems[:5]}
    if not approve(p):
        return {"saved": False, "reason": "el usuario rechazó el plan"}
    PLANS_DIR.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^\w-]", "_", p.project)[:40]  # el nombre viene del modelo: no es confiable
    path = PLANS_DIR / f"{safe}-{int(time.time())}.json"
    path.write_text(p.model_dump_json(indent=2), encoding="utf-8")
    try:
        shown = path.relative_to(ROOT)
    except ValueError:
        shown = path
    return {"saved": True, "path": str(shown)}

def uncovered(plan: Plan) -> list[str]:
    """Paquetes del package.json que el plan no menciona (lo calcula el código, no el modelo)."""
    deps = list_dependencies(plan.project)
    if "error" in deps:
        return []
    names = set(deps["dependencies"]) | set(deps["devDependencies"])
    return sorted(names - {i.package for i in plan.items})


_STRICT = ConfigDict(extra="forbid", strict=True)


class ListDepsArgs(BaseModel):
    model_config = _STRICT
    project: str = Field(pattern=r"^[A-Za-z0-9_-]{1,40}$")


class LatestArgs(BaseModel):
    model_config = _STRICT
    package: str = Field(min_length=1, max_length=214, pattern=NPM_NAME.pattern)


class CheckArgs(BaseModel):
    model_config = _STRICT
    package: str = Field(min_length=1, max_length=214, pattern=NPM_NAME.pattern)
    version: str = Field(max_length=64, pattern=VERSION.pattern)


class SearchArgs(BaseModel):
    model_config = _STRICT
    query: str = Field(min_length=3, max_length=200)


class SaveArgs(BaseModel):
    model_config = _STRICT
    plan: dict


ARG_MODELS = {
    "list_dependencies": ListDepsArgs,
    "latest_version": LatestArgs,
    "check_version": CheckArgs,
    "search_docs": SearchArgs,
    "save_plan": SaveArgs,
}


def check_args(name: str, args: dict) -> dict | None:
    """Valida lo que mandó el modelo antes de ejecutar nada. Devuelve un error o None."""
    model = ARG_MODELS.get(name)
    if model is None:
        return {"error": "tool_no_permitida", "tool": name}
    try:
        model.model_validate(args)
    except ValidationError as e:
        detail = [f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors()]
        return {"error": "argumentos_invalidos", "detail": detail[:3]}
    return None


def dispatch(name: str, args: dict, approve: Callable[[Plan], bool]) -> dict:
    try:
        if name == "list_dependencies":
            return list_dependencies(**args)
        if name == "latest_version":
            return latest_version(**args)
        if name == "check_version":
            return check_version(**args)
        if name == "search_docs":
            return search_docs(**args)
        if name == "save_plan":
            return save_plan(approve=approve, **args)
    except TypeError as e:
        return {"error": f"argumentos inválidos: {e}"}
    return {"error": f"tool desconocida: {name}"}


DECLARATIONS = [
    {
        "name": "list_dependencies",
        "description": "Lista las dependencias y devDependencies del package.json de un proyecto.",
        "parameters": {"type": "OBJECT", "properties": {
            "project": {"type": "STRING", "description": "Nombre del proyecto, por ejemplo legacy_a"}},
            "required": ["project"]},
    },
    {
        "name": "latest_version",
        "description": "Devuelve la última versión publicada de un paquete en el registry público de npm.",
        "parameters": {"type": "OBJECT", "properties": {
            "package": {"type": "STRING", "description": "Nombre exacto del paquete en npm"}},
            "required": ["package"]},
    },
    {
        "name": "check_version",
        "description": "Confirma si una versión exacta (X.Y.Z) de un paquete existe en el registry público de npm.",
        "parameters": {"type": "OBJECT", "properties": {
            "package": {"type": "STRING"},
            "version": {"type": "STRING", "description": "Versión exacta, por ejemplo 18.3.1"}},
            "required": ["package", "version"]},
    },
    {
        "name": "search_docs",
        "description": "Busca en la documentación indexada (React y Storybook). Escribí la consulta en inglés.",
        "parameters": {"type": "OBJECT", "properties": {
            "query": {"type": "STRING"}}, "required": ["query"]},
    },
    {
        "name": "save_plan",
        "description": "Propone el plan final de migración para que lo apruebe una persona. Llamala una sola vez.",
        "parameters": {"type": "OBJECT", "properties": {
            "plan": {"type": "OBJECT", "properties": {
                "project": {"type": "STRING"},
                "items": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
                    "package": {"type": "STRING"},
                    "current": {"type": "STRING"},
                    "target": {"type": "STRING"},
                    "action": {"type": "STRING", "enum": ["upgrade", "replace", "remove"]},
                    "reason": {"type": "STRING"},
                    "doc_urls": {"type": "ARRAY", "items": {"type": "STRING"}},
                }, "required": ["package", "current", "target", "action", "reason"]}},
            }, "required": ["project", "items"]}},
            "required": ["plan"]},
    },
]