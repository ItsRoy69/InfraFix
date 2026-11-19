from typing import Callable


def check_rest(operation: Callable[[], object], expected: object) -> list[str]:
    try:
        actual = operation()
    except Exception as exc:
        return [f"{type(exc).__name__}: {exc}"]
    return [] if actual == expected else [f"expected {expected!r}, got {actual!r}"]
