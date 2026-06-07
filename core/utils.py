from __future__ import annotations

from datetime import datetime, timedelta
from typing import Tuple


def hm_to_minutes(hm: str) -> int:
    h, m = hm.split(":")
    return int(h) * 60 + int(m)


def minutes_to_hm(minutes: int) -> str:
    minutes = minutes % (24 * 60)
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def add_minutes(hm: str, delta: int) -> str:
    return minutes_to_hm(hm_to_minutes(hm) + delta)


def overlap_open(start: str, end: str, open_hm: str, close_hm: str) -> bool:
    s, e = hm_to_minutes(start), hm_to_minutes(end)
    o, c = hm_to_minutes(open_hm), hm_to_minutes(close_hm)
    if close_hm == "23:59":
        c = 24 * 60 - 1
    return s >= o and e <= c


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def safe_int(text: str, default: int) -> int:
    try:
        return int(text)
    except Exception:
        return default
