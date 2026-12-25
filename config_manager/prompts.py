def parse_yes_no(answer: str, default: bool) -> bool | None:
    """Parse a yes/no answer; an empty answer uses the explicit default."""
    normalized = answer.strip().lower()
    if not normalized:
        return default
    if normalized in {"y", "yes", "д", "да"}:
        return True
    if normalized in {"n", "no", "н", "нет"}:
        return False
    return None
