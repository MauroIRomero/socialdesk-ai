from types import SimpleNamespace as NS

import pytest

from app.agent import loop, tools

PLAN = {"project": "p1", "items": [{
    "package": "a", "current": "1.0.0", "target": "2.0.0",
    "action": "upgrade", "reason": "versión vieja"}]}


@pytest.fixture
def fx(tmp_path, monkeypatch):
    (tmp_path / "fx" / "p1").mkdir(parents=True)
    (tmp_path / "fx" / "p1" / "package.json").write_text('{"name":"p1","dependencies":{"a":"1.0.0"}}')
    monkeypatch.setattr(tools, "FIXTURES", tmp_path / "fx")
    monkeypatch.setattr(tools, "PLANS_DIR", tmp_path / "plans")
    return tmp_path


def _resp(calls=(), text=""):
    return NS(candidates=[NS(content=NS(role="model", parts=[]))],
              function_calls=[NS(name=n, args=a) for n, a in calls],
              text=text, usage_metadata=NS(total_token_count=10))


def test_list_dependencies_and_traversal(fx):
    assert tools.list_dependencies("p1")["dependencies"] == {"a": "1.0.0"}
    assert "error" in tools.list_dependencies("../../.env")
    assert "error" in tools.list_dependencies("no_existe")


def test_latest_version_validates_name_and_handles_404(monkeypatch):
    assert "error" in tools.latest_version("../etc/passwd")
    monkeypatch.setattr(tools._http, "get", lambda *a, **k: NS(status_code=404))
    assert tools.latest_version("zzz-no-existe")["error"] == "paquete_no_encontrado"


def test_dispatch_unknown_tool_and_bad_args():
    assert "desconocida" in tools.dispatch("rm_rf", {}, lambda p: True)["error"]
    assert "inválidos" in tools.dispatch("latest_version", {"x": 1}, lambda p: True)["error"]


def test_save_plan_requires_approval(fx):
    r = tools.save_plan(PLAN, approve=lambda p: False)
    assert r["saved"] is False and not (fx / "plans").exists()
    r = tools.save_plan(PLAN, approve=lambda p: True)
    assert r["saved"] is True and len(list((fx / "plans").iterdir())) == 1


def test_loop_stops_at_step_limit(fx, monkeypatch):
    monkeypatch.setattr(loop, "_call", lambda c, cfg: _resp([("list_dependencies", {"project": "p1"})]))
    run = loop.run_agent("p1", approve=lambda p: True, max_steps=3)
    assert run.outcome == "limite_de_pasos" and run.steps == 3


PLAN_SAME = {**PLAN, "items": [{**PLAN["items"][0], "target": "1.0.0"}]}  # igual a la versión actual: respaldada


def _scripted(monkeypatch, *steps):
    it = iter(steps)
    monkeypatch.setattr(loop, "_call", lambda c, cfg: next(it))


def test_loop_stops_after_save_plan(fx, monkeypatch):
    monkeypatch.setattr(tools._http, "get", lambda *a, **k: NS(status_code=200, json=lambda: {"version": "2.0.0"}))
    for approved, expected in ((True, "plan_guardado"), (False, "plan_rechazado")):
        _scripted(monkeypatch, _resp([("latest_version", {"package": "a"})]),
                  _resp([("save_plan", {"plan": PLAN})]))
        assert loop.run_agent("p1", approve=lambda p, a=approved: a).outcome == expected


def test_loop_blocks_save_plan_with_unbacked_version(fx, monkeypatch):
    monkeypatch.setattr(loop, "_call", lambda c, cfg: _resp([("save_plan", {"plan": PLAN})]))
    run = loop.run_agent("p1", approve=lambda p: True, max_steps=3)
    assert run.outcome == "limite_de_pasos"
    assert run.trace[0]["result"]["error"] == "version_no_respaldada"
    assert not (fx / "plans").exists()


def test_unverified_targets_detects_invented_version():
    run = loop.Run(project="p", plan=PLAN, trace=[
        {"tool": "latest_version", "args": {"package": "a"}, "result": {"latest": "1.5.0"}}])
    assert loop.unverified_targets(run) == ["a"]

def test_save_plan_rejects_wrong_current(fx):
    bad = {"project": "p1", "items": [{"package": "a", "current": "a", "target": "b",
                                       "action": "replace", "reason": "x"}]}
    r = tools.save_plan(bad, approve=lambda p: True)
    assert r["error"] == "plan_inconsistente" and not (fx / "plans").exists()


def test_save_plan_rejects_replace_with_version_target(fx):
    bad = {"project": "p1", "items": [{"package": "a", "current": "1.0.0", "target": "9.0.0",
                                       "action": "replace", "reason": "x"}]}
    assert tools.save_plan(bad, approve=lambda p: True)["error"] == "plan_inconsistente"

def test_check_version_validates_input_and_handles_404(monkeypatch):
    assert "error" in tools.check_version("react", "latest")
    assert "error" in tools.check_version("react", "../x")
    assert "error" in tools.check_version("../x", "1.0.0")
    monkeypatch.setattr(tools._http, "get", lambda *a, **k: NS(status_code=404))
    assert tools.check_version("react", "99.0.0") == {"package": "react", "version": "99.0.0", "exists": False}


def test_unverified_targets_accepts_confirmed_version():
    plan = {"project": "p", "items": [{"package": "a", "current": "1.0.0", "target": "1.9.0",
                                       "action": "upgrade", "reason": "x"}]}
    ok = loop.Run(project="p", plan=plan, trace=[
        {"tool": "check_version", "args": {"package": "a", "version": "1.9.0"}, "result": {"exists": True}}])
    assert loop.unverified_targets(ok) == []
    no = loop.Run(project="p", plan=plan, trace=[
        {"tool": "check_version", "args": {"package": "a", "version": "1.9.0"}, "result": {"exists": False}}])
    assert loop.unverified_targets(no) == ["a"]


def test_unverified_targets_accepts_version_already_in_project():
    plan = {"project": "p", "items": [{"package": "a", "current": "1.0.0", "target": "1.0.0",
                                       "action": "upgrade", "reason": "se mantiene"}]}
    listed = {"tool": "list_dependencies", "args": {"project": "p"},
              "result": {"dependencies": {"a": "1.0.0"}, "devDependencies": {}}}
    assert loop.unverified_targets(loop.Run(project="p", plan=plan, trace=[listed])) == []
    assert loop.unverified_targets(loop.Run(project="p", plan=plan, trace=[])) == ["a"]


def test_default_step_budget_leaves_room_for_a_retry():
    assert loop.MAX_STEPS == 10

def test_malformed_arguments_come_back_as_errors(fx, monkeypatch):
    bad_calls = [
        ("latest_version", {"package": 123}),
        ("latest_version", {}),
        ("latest_version", {"package": "react", "extra": "x"}),
        ("check_version", {"package": "react", "version": "latest"}),
        ("list_dependencies", {"project": "../../.env"}),
        ("search_docs", {"query": ""}),
        ("save_plan", {"plan": "texto"}),
        ("borrar_todo", {"path": "/"}),
    ]
    monkeypatch.setattr(loop, "_call", lambda c, cfg: _resp(bad_calls))
    run = loop.run_agent("p1", approve=lambda p: True, max_steps=1)
    assert len(run.trace) == len(bad_calls)
    assert all("error" in t["result"] for t in run.trace)
    assert run.trace[-1]["result"]["error"] == "tool_no_permitida"
    assert not (fx / "plans").exists()


def test_loop_stops_when_token_budget_is_spent(fx, monkeypatch):
    monkeypatch.setattr(loop, "_call", lambda c, cfg: _resp([("list_dependencies", {"project": "p1"})]))
    run = loop.run_agent("p1", approve=lambda p: True, max_steps=10, max_tokens=25)
    assert run.outcome == "limite_de_tokens" and run.steps == 3

def test_save_plan_rejects_noop_upgrade_and_self_replace(fx):
    noop = {"project": "p1", "items": [{"package": "a", "current": "1.0.0", "target": "1.0.0",
                                        "action": "upgrade", "reason": "x"}]}
    selfrep = {"project": "p1", "items": [{"package": "a", "current": "1.0.0", "target": "a",
                                           "action": "replace", "reason": "x"}]}
    for bad in (noop, selfrep):
        assert tools.save_plan(bad, approve=lambda p: True)["error"] == "plan_inconsistente"


def test_loop_stops_when_the_registry_is_down(fx, monkeypatch):
    monkeypatch.setattr(tools, "RETRY_PAUSE", 0)
    def down(*a, **k):
        raise tools.httpx.ConnectError("caído")
    monkeypatch.setattr(tools._http, "get", down)
    monkeypatch.setattr(loop, "_call", lambda c, cfg: _resp(
        [("latest_version", {"package": f"p{i}"}) for i in range(3)]))
    run = loop.run_agent("p1", approve=lambda p: True)
    assert run.outcome == "falla_de_dependencia" and run.steps == 1


def test_uncovered_lists_packages_missing_from_the_plan(fx):
    plan = tools.Plan.model_validate({"project": "p1", "items": [
        {"package": "a", "current": "1.0.0", "target": "2.0.0", "action": "upgrade", "reason": "x"}]})
    assert tools.uncovered(plan) == []
    (fx / "fx" / "p1" / "package.json").write_text('{"name":"p1","dependencies":{"a":"1.0.0","b":"1.0.0"}}')
    assert tools.uncovered(plan) == ["b"]

def test_registry_calls_retry_once_on_transient_failure(monkeypatch):
    monkeypatch.setattr(tools, "RETRY_PAUSE", 0)
    answers = iter([tools.httpx.ConnectError("x"), NS(status_code=200, json=lambda: {"version": "1.2.3"})])

    def flaky(*a, **k):
        a_ = next(answers)
        if isinstance(a_, Exception):
            raise a_
        return a_

    monkeypatch.setattr(tools._http, "get", flaky)
    assert tools.latest_version("a") == {"package": "a", "latest": "1.2.3"}