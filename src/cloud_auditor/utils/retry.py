import time
from collections.abc import Callable
from typing import TypeVar

from botocore.exceptions import ClientError

from cloud_auditor.auth.aws import is_throttling_error

T = TypeVar("T")


def with_retry(
    func: Callable[[], T],
    *,
    max_attempts: int = 5,
    base_delay: float = 0.5,
) -> T:
    last_error: Exception | None = None
    for attempt in range(max_attempts):
        try:
            return func()
        except ClientError as exc:
            if not is_throttling_error(exc) or attempt == max_attempts - 1:
                raise
            last_error = exc
            time.sleep(base_delay * (2**attempt))
    if last_error:
        raise last_error
    raise RuntimeError("Retry loop exited unexpectedly")
