from datetime import date
from typing import Optional


def _parse_date(value: str) -> date:
    parts = value.split("-")
    return date(int(parts[0]), int(parts[1]), int(parts[2]))


def build_conditions(
    start: Optional[str] = None,
    end: Optional[str] = None,
    action: Optional[str] = None,
) -> tuple[list[str], list]:
    conditions: list[str] = []
    args: list = []
    idx = 1

    if start:
        conditions.append(f"time >= ${idx}::timestamptz")
        args.append(_parse_date(start))
        idx += 1
    if end:
        conditions.append(f"time <= ${idx}::timestamptz")
        args.append(_parse_date(end))
        idx += 1
    if action:
        conditions.append(f"action = ${idx}")
        args.append(action)
        idx += 1

    return conditions, args


def build_where(conditions: list[str]) -> str:
    return "WHERE " + " AND ".join(conditions) if conditions else ""
