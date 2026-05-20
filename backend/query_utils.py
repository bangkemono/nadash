from typing import Optional


def build_conditions(
    start: Optional[str] = None,
    end: Optional[str] = None,
    action: Optional[str] = None,
) -> tuple[list[str], list]:
    conditions: list[str] = []
    args: list = []
    idx = 1

    if start:
        conditions.append(f"time >= ${idx}::timestamp")
        args.append(start)
        idx += 1
    if end:
        conditions.append(f"time <= ${idx}::timestamp")
        args.append(end)
        idx += 1
    if action:
        conditions.append(f"action = ${idx}")
        args.append(action)
        idx += 1

    return conditions, args


def build_where(conditions: list[str]) -> str:
    return "WHERE " + " AND ".join(conditions) if conditions else ""
