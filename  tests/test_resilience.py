import pytest
from google.genai import errors as genai_errors
from pydantic import ValidationError
from app.resilience import call_with_retry
from app.schemas import Draft

def _no_wait(seconds):
    pass

class Fake429(genai_errors.APIError):
    def __init__(self, message="429 RESOURCE_EXHAUSTED"):
        Exception.__init__(self, message)  # evita depender del constructor del SDK
        self.code = 429

def test_retries_then_succeeds():
    calls = {"n": 0}
    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            Draft.model_validate_json("{roto")
        return "ok"
    assert call_with_retry(flaky, attempts=3, base_delay=0, sleep=_no_wait) == "ok"
    assert calls["n"] == 3

def test_gives_up_after_attempts():
    def always_bad():
        Draft.model_validate_json("{roto")
    with pytest.raises(ValidationError):
        call_with_retry(always_bad, attempts=2, base_delay=0, sleep=_no_wait)

def test_unknown_error_is_not_retried():
    calls = {"n": 0}
    def boom():
        calls["n"] += 1
        raise KeyError("x")
    with pytest.raises(KeyError):
        call_with_retry(boom, attempts=3, base_delay=0, sleep=_no_wait)
    assert calls["n"] == 1

def test_retries_on_429_then_succeeds():
    calls = {"n": 0}
    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise Fake429()
        return "ok"
    assert call_with_retry(flaky, attempts=3, base_delay=0, sleep=_no_wait) == "ok"
    assert calls["n"] == 3

def test_daily_quota_fails_fast():
    calls = {"n": 0}
    def exhausted():
        calls["n"] += 1
        raise Fake429("429 ... GenerateRequestsPerDayPerProjectPerModel-FreeTier ...")
    with pytest.raises(Fake429):
        call_with_retry(exhausted, attempts=3, base_delay=0, sleep=_no_wait)
    assert calls["n"] == 1

def test_waits_at_least_the_server_hint():
    waits = []
    calls = {"n": 0}
    def flaky():
        calls["n"] += 1
        if calls["n"] == 1:
            raise Fake429("429 RESOURCE_EXHAUSTED ... Please retry in 5.3s. ...")
        return "ok"
    assert call_with_retry(flaky, attempts=2, base_delay=0, sleep=waits.append) == "ok"
    assert waits and waits[0] >= 5.3