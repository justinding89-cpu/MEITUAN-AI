from __future__ import annotations

import hashlib
import json
import random
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


class MockSceneAPI:
    """Mock API layer used by the Agent.

    It intentionally behaves like real APIs: search, availability check, booking,
    route ETA, payment and notification all have latency, IDs and possible failures.
    """

    def __init__(self, db_path: str | Path = "data/shanghai_scene_db.json", deterministic: bool = True):
        p = Path(db_path)
        if not p.exists():
            p = Path(__file__).resolve().parents[1] / "data" / "shanghai_scene_db.json"
        self.db = json.loads(p.read_text(encoding="utf-8"))
        self.deterministic = deterministic

    def _sleep(self, lo: float = 0.05, hi: float = 0.22) -> None:
        time.sleep(random.uniform(lo, hi))

    def _stable_noise(self, *parts: Any) -> float:
        raw = "|".join(map(str, parts)).encode("utf-8")
        h = hashlib.sha256(raw).hexdigest()[:8]
        return int(h, 16) / 0xFFFFFFFF

    def search_places(self, tags: List[str], area_hint: Optional[str] = None, indoor: Optional[bool] = None, limit: int = 10) -> Dict[str, Any]:
        self._sleep()
        places = list(self.db["places"])
        scored = []
        for p in places:
            score = p.get("rating", 0)
            score += sum(1.2 for t in tags if t in p.get("tags", []))
            score += 1.0 if area_hint and area_hint in [p.get("area"), p.get("district")] else 0
            if indoor is not None:
                score += 0.8 if p.get("indoor") == indoor else -0.4
            score -= p.get("crowd_index", 0.5) * 0.35
            scored.append((score, p))
        scored.sort(key=lambda x: x[0], reverse=True)
        return {"items": [x[1] for x in scored[:limit]], "count": min(limit, len(scored))}

    def search_restaurants(self, area: str, tags: List[str], party_size: int, budget_per_person: int, avoid_spicy: bool = False, limit: int = 10) -> Dict[str, Any]:
        self._sleep()
        scored = []
        for r in self.db["restaurants"]:
            score = r.get("rating", 0)
            if r.get("area") == area or r.get("district") == area:
                score += 2.0
            elif area in r.get("area", ""):
                score += 1.0
            score += sum(0.9 for t in tags if t in r.get("tags", []))
            if r.get("avg_price", 999) <= budget_per_person:
                score += 0.8
            else:
                score -= min(2.0, (r.get("avg_price", 0) - budget_per_person) / 100)
            if avoid_spicy and r.get("spicy", 0) > 0.45:
                score -= 2.5
            if party_size >= 5 and "包间" in r.get("tags", []):
                score += 0.7
            score -= r.get("queue_min", 0) / 80
            scored.append((score, r))
        scored.sort(key=lambda x: x[0], reverse=True)
        return {"items": [x[1] for x in scored[:limit]], "count": min(limit, len(scored))}

    def check_ticket(self, place_id: str, date: str, count: int, time_slot: str) -> Dict[str, Any]:
        self._sleep()
        place = self.get_place(place_id)
        if not place:
            return {"available": False, "reason": "not_found"}
        base = int(place.get("ticket_capacity", 0))
        if not place.get("booking_required", False):
            return {"available": True, "left": 999, "price": place.get("ticket_price", 0), "reason": "free_or_walkin"}
        noise = self._stable_noise(place_id, date, time_slot)
        left = max(0, int(base * (1 - place.get("crowd_index", 0.5)) + noise * 18 - count))
        available = left >= count
        return {
            "available": available,
            "left": left,
            "price": place.get("ticket_price", 0),
            "reason": "ok" if available else "no_ticket",
        }

    def reserve_ticket(self, place_id: str, date: str, count: int, time_slot: str) -> Dict[str, Any]:
        self._sleep(0.08, 0.35)
        check = self.check_ticket(place_id, date, count, time_slot)
        if not check.get("available"):
            return {"ok": False, "code": "NO_TICKET", "message": "该时段余票不足", "detail": check}
        return {
            "ok": True,
            "code": "TICKET_RESERVED",
            "reservation_id": self._make_id("TKT", place_id, date, time_slot, count),
            "amount": check.get("price", 0) * count,
            "message": "门票已锁定，15分钟内可支付",
        }

    def check_table(self, restaurant_id: str, date: str, party_size: int, time_slot: str) -> Dict[str, Any]:
        self._sleep()
        r = self.get_restaurant(restaurant_id)
        if not r:
            return {"available": False, "reason": "not_found"}
        seats_map = r.get("seats", {})
        seats = seats_map.get(time_slot)
        if seats is None:
            # Real booking systems often accept off-peak custom slots. For demo, interpolate capacity.
            try:
                hh, mm = [int(x) for x in time_slot.split(":")]
                minute = hh * 60 + mm
            except Exception:
                minute = 18 * 60
            if 14 * 60 <= minute <= 17 * 60 + 15:
                seats = 14
            elif 10 * 60 <= minute <= 21 * 60:
                seats = 8
            else:
                seats = 0
        noise = self._stable_noise(restaurant_id, date, party_size, time_slot)
        adjusted = max(0, int(seats) - int(noise * 3))
        return {
            "available": adjusted >= party_size,
            "left": adjusted,
            "avg_price": r.get("avg_price", 0),
            "queue_min": r.get("queue_min", 0),
            "reason": "ok" if adjusted >= party_size else "no_seat",
        }

    def reserve_table(self, restaurant_id: str, date: str, party_size: int, time_slot: str) -> Dict[str, Any]:
        self._sleep(0.08, 0.35)
        check = self.check_table(restaurant_id, date, party_size, time_slot)
        if not check.get("available"):
            return {"ok": False, "code": "NO_SEAT", "message": "餐厅该时段无足够座位", "detail": check}
        return {
            "ok": True,
            "code": "TABLE_RESERVED",
            "reservation_id": self._make_id("TAB", restaurant_id, date, party_size, time_slot),
            "message": f"已预留{time_slot}餐位，保留15分钟",
        }

    def route_eta(self, from_area: str, to_area: str, mode: str = "地铁/步行") -> Dict[str, Any]:
        self._sleep(0.03, 0.18)
        matrix = self.db.get("transport_matrix_min", {})
        direct = matrix.get(from_area, {}).get(to_area)
        if direct is None:
            direct = matrix.get(to_area, {}).get(from_area)
        if direct is None:
            # Default city-center heuristic.
            direct = 18 + int(self._stable_noise(from_area, to_area) * 20)
        congestion = 1 + self._stable_noise("traffic", from_area, to_area) * 0.25
        minutes = int(direct * congestion)
        return {"minutes": minutes, "mode": mode, "from": from_area, "to": to_area, "confidence": 0.84}

    def weather(self, city: str, date: str) -> Dict[str, Any]:
        self._sleep(0.02, 0.10)
        options = [
            {"condition": "多云", "rain_prob": 0.15, "temp": "22-28℃", "outdoor_ok": True},
            {"condition": "小雨", "rain_prob": 0.65, "temp": "21-25℃", "outdoor_ok": False},
            {"condition": "晴", "rain_prob": 0.05, "temp": "23-30℃", "outdoor_ok": True},
        ]
        idx = int(self._stable_noise(city, date) * len(options)) % len(options)
        return options[idx]

    def create_order(
        self,
        action_type: str = "local_trip_bundle",
        payload: Optional[Dict[str, Any]] = None,
        items: Optional[List[Any]] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """Create a mock bundled order / schedule draft.

        The Agent may call this tool either as:
        - create_order(action_type=..., payload={...})
        - create_order(action_type=..., items=[...], other_key=...)

        Accepting both forms keeps the demo robust when Streamlit reruns or when
        the action payload is extended in the UI.
        """
        self._sleep(0.10, 0.30)
        merged_payload: Dict[str, Any] = {}
        if isinstance(payload, dict):
            merged_payload.update(payload)
        if items is not None:
            merged_payload["items"] = items
        merged_payload.update(kwargs)
        return {
            "ok": True,
            "order_id": self._make_id("ORD", action_type, json.dumps(merged_payload, ensure_ascii=False, sort_keys=True)),
            "status": "created",
            "payload": merged_payload,
            "message": "Mock订单已创建，可在Demo中确认支付",
        }

    def notify(self, channel: str, recipients: List[str], text: str) -> Dict[str, Any]:
        self._sleep(0.04, 0.16)
        return {
            "ok": True,
            "channel": channel,
            "recipients": recipients,
            "message_id": self._make_id("MSG", channel, ",".join(recipients), text[:16]),
            "message": "行程已发送给同行人，等待确认",
        }

    def collect_confirmations(self, participants: List[str]) -> Dict[str, Any]:
        self._sleep(0.06, 0.18)
        states = []
        for p in participants:
            noise = self._stable_noise("confirm", p)
            if noise > 0.82:
                states.append({"name": p, "status": "有条件同意", "note": "希望少排队/少走路"})
            else:
                states.append({"name": p, "status": "已确认", "note": "OK"})
        return {"ok": True, "confirmations": states, "all_green": all(s["status"] == "已确认" for s in states)}

    def get_place(self, place_id: str) -> Optional[Dict[str, Any]]:
        return next((p for p in self.db["places"] if p["id"] == place_id), None)

    def get_restaurant(self, restaurant_id: str) -> Optional[Dict[str, Any]]:
        return next((r for r in self.db["restaurants"] if r["id"] == restaurant_id), None)

    def _make_id(self, prefix: str, *parts: Any) -> str:
        raw = "|".join(map(str, parts)).encode("utf-8")
        return f"{prefix}-{hashlib.sha1(raw).hexdigest()[:10].upper()}"
