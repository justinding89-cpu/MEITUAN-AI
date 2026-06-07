from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class UserProfile:
    raw_goal: str
    city: str = "上海"
    start_area: str = "人民广场"
    date: str = "周末"
    start_time: str = "14:00"
    window_hours: float = 5.0
    party_size: int = 4
    relation: str = "朋友"
    budget_per_person: int = 300
    child_age: Optional[int] = None
    fitness_limit: bool = False
    senior: bool = False
    prefer_indoor: bool = False
    prefer_outdoor: bool = False
    avoid_spicy: bool = False
    food_preference: str = "不限"
    style_tags: List[str] = field(default_factory=list)
    must_have: List[str] = field(default_factory=list)
    avoid: List[str] = field(default_factory=list)

    # More fine-grained natural-language intent. These fields let the local
    # planner truly react to prompt wording instead of only changing hard
    # sidebar parameters. They are optional and safe when LLM is disabled.
    main_intent: str = "auto"          # landmark / culture / art / nature / shopping / cafe / nightlife / auto
    after_intent: str = "auto"         # night_view / walk / cafe / shopping / bar / art / quiet / auto
    food_tags: List[str] = field(default_factory=list)
    after_tags: List[str] = field(default_factory=list)
    prefer_niche: bool = False
    crowd_sensitive: bool = False
    queue_sensitive: bool = False
    max_queue_min: Optional[int] = None
    strict_budget: bool = False
    prefer_photo: bool = False
    prefer_chat: bool = False


@dataclass
class ToolCall:
    tool: str
    args: Dict[str, Any]
    ok: bool
    result: Dict[str, Any]
    latency_ms: int


@dataclass
class PlanItem:
    title: str
    place_id: str
    place_name: str
    area: str
    start: str
    end: str
    duration_min: int
    kind: str
    reason: str
    action_required: bool = False
    action_status: str = "待确认"
    price: int = 0
    backup: Optional[str] = None


@dataclass
class ExecutableAction:
    action_id: str
    label: str
    tool: str
    payload: Dict[str, Any]
    status: str = "待执行"
    risk: str = "低"


@dataclass
class PlanResult:
    title: str
    summary: str
    profile: UserProfile
    items: List[PlanItem]
    actions: List[ExecutableAction]
    total_cost: int
    route_minutes: int
    warnings: List[str]
    exceptions_handled: List[str]
    alternatives: List[str]
    tool_calls: List[ToolCall]
    design_notes: List[str]
    scorecard: Dict[str, Any]
    share_text: str
