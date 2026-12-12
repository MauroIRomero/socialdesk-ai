import logging
import random
import time
import re
from google.genai import errors as genai_errors
from pydantic import ValidationError

logger = logging.getLogger("uvicorn.error")
RETRYABLE_CODES = {429, 500, 502, 503, 504}
RETRY_IN_RE = re.compile(r"retry in (\d+(?:\.\d+)?)s", re.IGNORECASE)
MAX_WAIT = 30.0

def server_delay(exc) -> float | None:
    m = RETRY_IN_RE.search(str(exc))
    return float(m.group(1)) if m else None

def call_with_retry(fn, attempts: int = 3, base_delay: float = 2.0, sleep=time.sleep):
    for attempt in range(1, attempts + 1):
        try:
            return fn()
        except genai_errors.APIError as exc:
            code = getattr(exc, "code", None)
            if code not in RETRYABLE_CODES or "PerDay" in str(exc) or attempt == attempts:
                raise
            reason = f"error {code}"
            hint = server_delay(exc)
        except ValidationError:
            if attempt == attempts:
                raise
            reason = "respuesta inválida"
            hint = None
        delay = base_delay * (2 ** (attempt - 1)) + random.uniform(0, 0.5)
        if hint is not None:
            delay = max(delay, hint + random.uniform(0.2, 1.0))
        delay = min(delay, MAX_WAIT)
        logger.warning("reintento %s/%s por %s; espero %.1fs", attempt, attempts, reason, delay)
        sleep(delay)