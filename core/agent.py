from __future__ import annotations

import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from core.llm_client import OpenAICompatibleClient
from core.models import ExecutableAction, PlanItem, PlanResult, UserProfile
from core.utils import add_minutes, hm_to_minutes, minutes_to_hm, overlap_open
from tools.mock_api import MockSceneAPI
from tools.tool_runner import ToolRunner


class LocalSceneAgent:
    """Local scene planning and execution Agent.

    Design target:
    - Accept one natural-language goal.
    - Produce a feasible 4-6h play→eat→after plan.
    - Check tickets/seats/routes through tools.
    - Repair no-ticket/no-seat/time-conflict cases.
    - Create executable mock actions.
    """

    def __init__(self, db_path: str | Path = "data/shanghai_scene_db.json"):
        self.api = MockSceneAPI(db_path)
        self.llm = OpenAICompatibleClient()
        self.db = self.api.db
        self.runner = ToolRunner()

    def reset(self) -> None:
        self.runner = ToolRunner()

    # -------------------- Main entry --------------------
    def plan(self, raw_goal: str, overrides: Optional[Dict[str, Any]] = None) -> PlanResult:
        t0 = time.perf_counter()
        self.reset()
        profile = self.parse_profile(raw_goal)
        if overrides:
            for k, v in overrides.items():
                if hasattr(profile, k) and v not in [None, "", []]:
                    setattr(profile, k, v)
        profile.city = profile.city or "上海"
        profile.start_area = profile.start_area or "人民广场"

        weather = self.runner.run("weather", self.api.weather, city=profile.city, date=profile.date)
        if weather.get("rain_prob", 0) > 0.55:
            profile.prefer_indoor = True
            if "雨天可行" not in profile.style_tags:
                profile.style_tags.append("雨天可行")

        tags = self._profile_tags(profile)
        # retrieve candidates through tools
        place_result = self.runner.run("search_places", self.api.search_places, tags=tags, area_hint=None, indoor=True if profile.prefer_indoor else None, limit=16)
        candidates = place_result.get("items", [])
        candidates = self._rank_places(candidates, profile, weather)

        # parallel check availability and routes for top candidates
        primary, ticket_info, route_to_primary = self._select_primary_place(candidates, profile)
        exceptions: List[str] = []
        alternatives: List[str] = []
        if not primary:
            primary = candidates[0]
            exceptions.append("检索异常：未找到完全匹配的景点，使用评分最高的可行候选。")
        if ticket_info and ticket_info.get("reason") == "no_ticket":
            exceptions.append(f"余票异常：{primary['name']} 当前时段余票不足，已自动切换到备选。")
            alternatives.append(primary["name"])
            primary, ticket_info, route_to_primary = self._select_primary_place(candidates[1:], profile)

        # pick restaurant near primary area and check seats
        meal_time = self._infer_meal_time(profile.start_time, profile.window_hours)
        restaurant, table_info, restaurant_backups = self._select_restaurant(primary, profile, meal_time)
        if table_info and table_info.get("reason") == "no_seat":
            exceptions.append(f"餐位异常：首选餐厅无足够座位，已切换到 {restaurant['name']}。")
        alternatives.extend(restaurant_backups[:3])

        # pick after activity
        after = self._select_after_activity(primary, restaurant, profile, candidates)

        # assemble and repair schedule
        items, route_minutes, schedule_warnings = self._build_schedule(profile, primary, restaurant, after, meal_time)
        exceptions.extend(schedule_warnings)
        if schedule_warnings:
            # try compact mode by shortening optional after item
            items, route_minutes, repaired = self._repair_time_conflict(profile, primary, restaurant, after, meal_time)
            exceptions.extend(repaired)

        warnings = self._make_warnings(profile, weather, primary, restaurant, after)
        total_cost = self._estimate_cost(profile, primary, restaurant, after)
        actions = self._make_actions(profile, primary, restaurant, after, items, meal_time)

        compact = {
            "title": f"{profile.window_hours:g}小时{profile.relation}上海出游方案",
            "weather": weather,
            "route": [{"time": f"{x.start}-{x.end}", "name": x.place_name, "kind": x.kind} for x in items],
            "cost": total_cost,
            "warnings": warnings[:3],
        }
        llm_summary = self.llm.polish_plan(compact)
        summary = llm_summary or self._default_summary(profile, primary, restaurant, after, weather)

        generation_seconds = round(time.perf_counter() - t0, 2)
        scorecard = self._scorecard(items, generation_seconds, route_minutes, exceptions)
        design_notes = [
            f"自然语言意图：主体验={profile.main_intent}，饭后={profile.after_intent}，餐饮偏好={profile.food_preference}，规避={profile.avoid or '无'}。",
            "动态评分：自然语言中的小众/夜景/咖啡/散步/少排队/不吃辣/不要某地会直接改变候选分数。",
            "多样化选择：在满足硬约束的Top-K候选内做稳定扰动，同一提示词稳定，不同提示词会换方案。",
            "工具链：地点检索 → 天气 → 余票 → 路线ETA → 餐位 → 订单/通知Mock API。",
            "异常覆盖：无票、无座、时间冲突、雨天户外风险均有自动修复或备选。",
            "执行闭环：计划不是纯推荐，输出可一键锁票、订座、创建订单并分享给同行人。",
        ]
        share_text = self._share_text(profile, items, total_cost, warnings)
        return PlanResult(
            title=f"把事情做完：{profile.relation}·{profile.city}{profile.window_hours:g}小时方案",
            summary=summary,
            profile=profile,
            items=items,
            actions=actions,
            total_cost=total_cost,
            route_minutes=route_minutes,
            warnings=warnings,
            exceptions_handled=exceptions,
            alternatives=list(dict.fromkeys([a for a in alternatives if a])),
            tool_calls=self.runner.calls,
            design_notes=design_notes,
            scorecard=scorecard,
            share_text=share_text,
        )

    # -------------------- NLU --------------------
    def parse_profile(self, raw_goal: str) -> UserProfile:
        """Extract hard constraints + soft intent from one natural-language goal.

        The original demo only synchronized a few sidebar parameters. This version
        keeps the same hard fields but also extracts main/after/food/avoid/queue
        preferences so downstream scoring can actually change the plan when the
        prompt changes.
        """
        p = UserProfile(raw_goal=raw_goal)
        llm_json = self.llm.json_extract_profile(raw_goal)
        if llm_json:
            for k, v in llm_json.items():
                if hasattr(p, k) and v not in [None, "", []]:
                    setattr(p, k, v)
        text = raw_goal or ""
        text_l = text.lower()
        after_trigger_match = re.search(r"(?:饭后|吃完饭|吃完|晚饭后|餐后)", text)
        pre_after_text = text[:after_trigger_match.start()] if after_trigger_match else text
        pre_after_l = pre_after_text.lower()

        def add_unique(target: List[str], values: List[str] | str) -> None:
            if isinstance(values, str):
                values = [values]
            for value in values:
                if value and value not in target:
                    target.append(value)

        if "上海" in text:
            p.city = "上海"
        start_match = re.search(r"从\s*([\u4e00-\u9fa5A-Za-z0-9·（）()]+?)\s*(?:出发|开始)", text)
        if start_match:
            area = start_match.group(1)
            p.start_area = area.replace("上海市", "").replace("附近", "").replace("地铁站", "")

        if any(x in text for x in ["孩子", "娃", "亲子", "小朋友", "老婆孩子"]):
            p.relation = "亲子"
            p.party_size = max(p.party_size, 3)
            add_unique(p.style_tags, "亲子")
        if any(x in text for x in ["朋友", "聚会", "同学", "团建", "搭子"]):
            p.relation = "朋友"
            add_unique(p.style_tags, "朋友")
        if any(x in text for x in ["情侣", "女朋友", "男朋友", "对象", "约会"]):
            p.relation = "情侣"
            p.party_size = 2
            add_unique(p.style_tags, "情侣")
        if any(x in text for x in ["老人", "爸妈", "父母", "长辈"]):
            p.senior = True
            p.relation = "老人同行"
            add_unique(p.style_tags, "长辈")

        child_age = re.search(r"(\d+)\s*岁", text)
        if child_age:
            p.child_age = int(child_age.group(1))
            if p.child_age <= 8:
                p.relation = "亲子"
                add_unique(p.style_tags, "亲子")
        party = re.search(r"(\d+)\s*(?:个人|人|位)(?!岁)", text)
        if party:
            p.party_size = max(1, int(party.group(1)))
        hour_range = re.search(r"(\d+(?:\.\d+)?)\s*(?:-|到|~|—|－)\s*(\d+(?:\.\d+)?)\s*(?:小时|h)", text, re.I)
        hour = re.search(r"(\d+(?:\.\d+)?)\s*(?:小时|h)", text, re.I)
        if hour_range:
            p.window_hours = round((float(hour_range.group(1)) + float(hour_range.group(2))) / 2, 1)
        elif hour:
            p.window_hours = float(hour.group(1))
        if "4-6" in text or "4到6" in text:
            p.window_hours = 5
        time_match = re.search(r"(上午|下午|晚上|中午|傍晚)?\s*(\d{1,2})(?:[:：](\d{1,2})|点(半|\d{0,2}分?)?)", text)
        if time_match:
            prefix, h, minute_colon, minute_after = time_match.groups()
            hh = int(h)
            mm = 0
            if minute_colon:
                mm = int(minute_colon)
            elif minute_after == "半":
                mm = 30
            elif minute_after:
                mm = int(re.sub(r"\D", "", minute_after) or 0)
            if prefix in ["下午", "晚上", "傍晚"] and hh < 12:
                hh += 12
            if prefix == "中午" and hh < 11:
                hh += 12
            p.start_time = f"{hh:02d}:{mm:02d}"
        elif "下午" in text:
            p.start_time = "14:00"
        elif "上午" in text:
            p.start_time = "09:30"
        elif "晚上" in text or "傍晚" in text:
            p.start_time = "18:00"
        budget = re.search(r"(?:预算|人均预算|人均|每人)[^\d]{0,12}(\d+)", text)
        if budget:
            p.budget_per_person = int(budget.group(1))
        if any(x in text for x in ["预算内", "别超预算", "不要超预算", "控制预算", "便宜", "性价比"]):
            p.strict_budget = True
            add_unique(p.style_tags, "预算友好")

        if any(x in text for x in ["少走", "体力", "腿", "不累", "不要太累", "别太累", "健身限制", "走不动", "轻松"]):
            p.fitness_limit = True
            add_unique(p.style_tags, "低体力")
        if any(x in text for x in ["室内", "下雨", "雨天", "热", "晒", "空调"]):
            p.prefer_indoor = True
            add_unique(p.style_tags, ["室内", "雨天可行"])
        if any(x in text for x in ["户外", "公园", "自然", "江边", "滨江", "citywalk", "Citywalk", "散步"]):
            p.prefer_outdoor = True
            add_unique(p.style_tags, ["自然风光", "城市景观"])
        if any(x in text for x in ["不辣", "少辣", "清淡", "小孩不能吃辣", "不吃太辣", "不要太辣", "可不辣"]):
            p.avoid_spicy = True
            add_unique(p.food_tags, ["不辣", "可不辣", "清淡"])
        if any(x in text for x in ["不用排太久", "少排队", "不想排队", "不要排队", "排队短", "不用等位", "别等位"]):
            p.queue_sensitive = True
            p.max_queue_min = p.max_queue_min or 25
        if any(x in text for x in ["人少", "不要游客", "别太游客", "避开人群", "安静", "小众", "不网红", "不想挤"]):
            p.prefer_niche = True
            p.crowd_sensitive = True
            add_unique(p.style_tags, "小众")
        if any(x in text for x in ["拍照", "出片", "好看", "好拍", "打卡"]):
            p.prefer_photo = True
            add_unique(p.style_tags, "拍照")
        if any(x in text for x in ["聊天", "坐坐", "叙旧", "休息", "慢一点"]):
            p.prefer_chat = True

        # Food intent: map wording to restaurant tags/cuisine preferences.
        food_rules = [
            ("本帮菜", ["本帮", "上海菜", "上海本地", "本地菜", "老字号", "上海味"], ["上海菜", "上海味", "经典"]),
            ("江浙菜", ["江浙", "杭帮", "苏浙"], ["江浙菜", "不辣"]),
            ("点心", ["点心", "小笼", "生煎", "小吃", "汤团", "馄饨"], ["点心", "小吃", "小笼"]),
            ("粤菜", ["粤菜", "烧鹅", "早茶"], ["粤菜"]),
            ("咖啡/下午茶", ["咖啡", "下午茶", "brunch", "早午餐"], ["咖啡", "下午茶", "聊天"]),
            ("素食", ["素食", "吃素"], ["素食"]),
            ("海鲜", ["海鲜", "鱼", "黄鱼"], ["海鲜", "黄鱼"]),
            ("酒吧", ["酒吧", "小酌", "喝一杯", "夜宵"], ["酒吧", "夜宵", "营业晚"]),
        ]
        for preference, words, tags in food_rules:
            if any(w.lower() in pre_after_l for w in words):
                p.food_preference = preference
                add_unique(p.food_tags, tags)

        # Main activity intent. Use only the text before 饭后/吃完 so after-meal
        # preferences such as “饭后咖啡/商场” do not override the main activity.
        main_text = pre_after_text
        if any(x in main_text for x in ["辨识度", "地标", "上海特色", "第一次来上海", "经典", "代表性"]):
            p.main_intent = "landmark"
            add_unique(p.style_tags, ["经典必去", "城市景观"])
        if any(x in main_text for x in ["历史", "建筑", "文化", "老上海", "街区", "弄堂", "海派"]):
            p.main_intent = "culture"
            add_unique(p.style_tags, ["文化体验", "历史古迹", "历史建筑"])
        if any(x in main_text for x in ["艺术", "美术馆", "展览", "博物馆", "设计"]):
            p.main_intent = "art"
            add_unique(p.style_tags, ["艺术", "文化体验", "室内"])
        if any(x in main_text for x in ["自然", "公园", "湿地", "露营", "花", "动物"]):
            p.main_intent = "nature"
            add_unique(p.style_tags, ["自然风光", "户外"])
        if any(x in main_text for x in ["购物", "商场", "买东西", "逛街"]):
            p.main_intent = "shopping"
            add_unique(p.style_tags, ["购物", "商业街区"])
        if any(x in main_text for x in ["咖啡", "书店", "坐坐", "慢节奏"]):
            if p.main_intent == "auto":
                p.main_intent = "cafe"
            add_unique(p.style_tags, ["咖啡", "书店", "文艺"])
        if any(x in main_text for x in ["夜生活", "晚上玩", "酒吧", "餐酒吧"]):
            p.main_intent = "nightlife"
            add_unique(p.style_tags, ["夜生活", "餐酒吧"])

        # After-meal intent. Only the segment after 饭后/吃完/晚饭后 has priority.
        after_segment = ""
        after_match = re.search(r"(?:饭后|吃完饭|吃完|晚饭后|餐后)(.*)$", text)
        if after_match:
            after_segment = after_match.group(1)
        after_text = after_segment or text
        after_no_night = any(x in after_text for x in ["不要夜景", "不看夜景", "别看夜景", "不要看夜景"])
        if after_no_night:
            add_unique(p.avoid, "夜景")
        if (not after_no_night) and any(x in after_text for x in ["夜景", "灯光", "看江景", "看夜景", "黄浦江"]):
            p.after_intent = "night_view"
            add_unique(p.after_tags, ["夜景", "城市景观"])
        if any(x in after_text for x in ["散步", "走走", "citywalk", "压马路", "江边", "滨江"]):
            p.after_intent = "walk" if p.after_intent == "auto" else p.after_intent
            add_unique(p.after_tags, ["城市漫步", "城市景观", "免费"])
        if any(x in after_text for x in ["咖啡", "坐坐", "下午茶", "聊天", "休息"]):
            p.after_intent = "cafe"
            add_unique(p.after_tags, ["咖啡", "书店", "文艺"])
        if any(x in after_text for x in ["酒吧", "小酌", "喝一杯", "夜生活"]):
            p.after_intent = "bar"
            add_unique(p.after_tags, ["夜生活", "餐酒吧"])
        if any(x in after_text for x in ["逛街", "购物", "商场"]):
            p.after_intent = "shopping"
            add_unique(p.after_tags, ["购物", "商业街区"])
        if any(x in after_text for x in ["艺术", "展览", "美术馆", "博物馆"]):
            p.after_intent = "art"
            add_unique(p.after_tags, ["艺术", "文化体验", "室内"])
        if any(x in after_text for x in ["安静", "人少", "小众", "不挤"]):
            p.after_intent = "quiet" if p.after_intent == "auto" else p.after_intent
            p.crowd_sensitive = True
            p.prefer_niche = True
            add_unique(p.after_tags, ["小众", "文艺"])

        # Keep original explicit style words.
        for tag in ["经典必去", "文化体验", "自然风光", "城市景观", "历史古迹", "艺术", "夜景", "咖啡", "小吃", "购物", "小众", "文艺", "书店", "校园"]:
            if tag in text:
                add_unique(p.style_tags, tag)

        # Extract must-have and avoid entities from the actual database names/areas.
        entities: List[str] = []
        for place in self.db.get("places", []):
            entities.extend([place.get("name", ""), place.get("area", "")])
        for restaurant in self.db.get("restaurants", []):
            entities.extend([restaurant.get("name", ""), restaurant.get("area", ""), restaurant.get("cuisine", "")])
        aliases = ["外滩", "东方明珠", "迪士尼", "博物馆", "美术馆", "豫园", "南京路", "南京东路", "陆家嘴", "徐汇滨江", "新天地", "武康路", "苏州河", "北外滩"]
        entities.extend(aliases)
        entities = sorted({e for e in entities if e and len(e) >= 2}, key=len, reverse=True)

        negative_markers = ["不要", "不去", "别去", "避开", "不想去", "不要再", "换个不是", "不吃", "不考虑"]
        positive_markers = ["想去", "要去", "必须去", "一定要", "优先", "先玩", "先去", "安排", "看", "体验"]
        for entity in entities:
            if entity not in text:
                continue
            idx = text.find(entity)
            before = text[max(0, idx - 8): idx]
            if any(m in before for m in negative_markers):
                add_unique(p.avoid, entity)
            elif any(m in before for m in positive_markers) or entity in aliases:
                # If the entity appears without negative wording, treat well-known POI
                # mentions as soft must-have, not a hard override.
                if not any(m in before for m in negative_markers):
                    add_unique(p.must_have, entity)

        # Common semantic avoid phrases that are not place names.
        if any(x in text for x in ["不要游客感", "别太游客", "不要网红", "不网红"]):
            add_unique(p.avoid, ["游客", "网红"])
        if any(x in text for x in ["不要外滩", "不去外滩", "换个不是外滩", "外滩去过"]):
            add_unique(p.avoid, "外滩")
        if any(x in text for x in ["不要南京东路", "不去南京东路", "南京东路去过"]):
            add_unique(p.avoid, "南京东路")
        if any(x in text for x in ["不要老吉士", "不吃老吉士", "老吉士去过"]):
            add_unique(p.avoid, "老吉士")

        return p

    def _profile_tags(self, p: UserProfile) -> List[str]:
        tags = list(p.style_tags)
        if p.relation in ["亲子", "朋友", "情侣"]:
            tags.append(p.relation)
        if p.senior or p.fitness_limit:
            tags.extend(["低体力", "室内"])
        if p.prefer_indoor:
            tags.extend(["室内", "雨天可行"])
        if p.prefer_outdoor:
            tags.extend(["自然风光", "城市景观"])
        intent_tag_map = {
            "landmark": ["经典必去", "城市景观"],
            "culture": ["文化体验", "历史古迹", "历史建筑"],
            "art": ["艺术", "文化体验", "室内"],
            "nature": ["自然风光", "户外"],
            "shopping": ["购物", "商业街区"],
            "cafe": ["咖啡", "书店", "文艺"],
            "nightlife": ["夜生活", "餐酒吧"],
        }
        tags.extend(intent_tag_map.get(p.main_intent, []))
        if p.prefer_niche:
            tags.extend(["小众", "文艺"])
        if p.prefer_photo:
            tags.append("拍照")
        if not tags:
            tags = ["城市景观", "经典必去", "朋友"]
        return list(dict.fromkeys(tags))

    def _matches_any(self, obj: Dict[str, Any], values: List[str]) -> bool:
        """Whether an entity/tag/area/name matches any user-supplied keyword."""
        if not values:
            return False
        haystack = " ".join(
            str(x)
            for x in [
                obj.get("name", ""), obj.get("area", ""), obj.get("district", ""),
                obj.get("category", ""), obj.get("cuisine", ""), obj.get("description", ""),
                " ".join(obj.get("tags", [])),
            ]
        )
        return any(v and v in haystack for v in values)

    def _avoid_penalty(self, obj: Dict[str, Any], p: UserProfile) -> float:
        if not p.avoid:
            return 0.0
        haystack = " ".join(
            str(x)
            for x in [
                obj.get("name", ""), obj.get("area", ""), obj.get("district", ""),
                obj.get("category", ""), obj.get("cuisine", ""), obj.get("description", ""),
                " ".join(obj.get("tags", [])),
            ]
        )
        penalty = 0.0
        for avoid in p.avoid:
            if avoid and avoid in haystack:
                penalty += 999.0 if avoid in obj.get("name", "") or avoid == obj.get("area") else 6.0
        return penalty

    def _stable_jitter(self, p: UserProfile, purpose: str, item_id: str, magnitude: float = 0.35) -> float:
        """Small deterministic diversity. Same prompt is stable; different prompt can rotate Top-K."""
        raw = f"{p.raw_goal}|{purpose}|{item_id}".encode("utf-8")
        h = hashlib.sha256(raw).hexdigest()[:8]
        return (int(h, 16) / 0xFFFFFFFF - 0.5) * 2 * magnitude

    def _choose_from_scored(self, scored: List[Tuple[float, Dict[str, Any]]], p: UserProfile, purpose: str, top_k: int = 4) -> Optional[Dict[str, Any]]:
        """Pick from a high-quality Top-K instead of always taking global #1.

        Hard constraints are already encoded as huge penalties. Within close-scoring
        candidates, prompt-dependent jitter creates visible variety across prompts
        without making the same prompt unstable.
        """
        if not scored:
            return None
        scored = sorted(scored, key=lambda x: x[0], reverse=True)
        best = scored[0][0]
        # Only diversify candidates that are close enough to the best score.
        pool = [(score, item) for score, item in scored[: max(1, top_k)] if best - score <= 1.8]
        if not pool:
            pool = scored[:1]
        diversified = [
            (score + self._stable_jitter(p, purpose, item.get("id", item.get("name", ""))), item)
            for score, item in pool
        ]
        diversified.sort(key=lambda x: x[0], reverse=True)
        return diversified[0][1]

    def _fast_route_minutes(self, from_area: str, to_area: str) -> int:
        """Fast deterministic ETA estimate for internal ranking without Mock API sleep/log noise."""
        if not from_area or not to_area or from_area == to_area:
            return 0
        matrix = self.db.get("transport_matrix_min", {})
        direct = matrix.get(from_area, {}).get(to_area)
        if direct is None:
            direct = matrix.get(to_area, {}).get(from_area)
        if direct is None:
            raw = f"route|{from_area}|{to_area}".encode("utf-8")
            direct = 18 + int((int(hashlib.sha256(raw).hexdigest()[:8], 16) / 0xFFFFFFFF) * 20)
        return int(direct)

    # -------------------- Ranking and selection --------------------
    def _rank_places(self, candidates: List[Dict[str, Any]], p: UserProfile, weather: Dict[str, Any]) -> List[Dict[str, Any]]:
        scored: List[Tuple[float, Dict[str, Any]]] = []
        intent_weights = {
            "landmark": {"经典必去": 2.2, "城市景观": 1.8, "地标观景": 1.4, "历史古迹": 0.7},
            "culture": {"文化体验": 2.2, "历史古迹": 1.8, "历史建筑": 1.8, "建筑": 1.1},
            "art": {"艺术": 2.5, "文艺": 1.4, "室内": 0.8, "文化体验": 0.8},
            "nature": {"自然风光": 2.4, "公园": 1.6, "户外": 1.0, "湿地": 1.6},
            "shopping": {"购物": 2.4, "商业街区": 1.8, "小店": 0.8},
            "cafe": {"咖啡": 2.0, "书店": 1.6, "文艺": 1.2},
            "nightlife": {"夜生活": 2.4, "餐酒吧": 1.5, "夜景": 1.0},
        }
        preferred = intent_weights.get(p.main_intent, {})
        for place in candidates:
            tags = place.get("tags", [])
            score = place.get("rating", 0)
            score += self._stable_jitter(p, "primary_rank", place.get("id", ""), 0.25)

            if p.child_age is not None or p.relation == "亲子":
                score += place.get("child_fit", 0) * 3
            if p.senior:
                score += place.get("senior_fit", 0) * 3
            if p.fitness_limit:
                score += 2.5 if place.get("difficulty") == "低" else -2.0
                score += place.get("fitness_fit", 0) * 1.2
            if p.prefer_indoor:
                score += 2.2 if place.get("indoor") else -0.9
            if p.prefer_outdoor:
                score += 1.5 if place.get("outdoor") else -0.2
            if not weather.get("outdoor_ok", True) and place.get("outdoor") and not place.get("indoor"):
                score -= 3.5
            if p.prefer_niche:
                score += 2.2 if "小众" in tags else 0
                score -= place.get("crowd_index", 0.5) * 2.6
            elif p.crowd_sensitive:
                score -= place.get("crowd_index", 0.5) * 2.0
            if p.prefer_photo and "拍照" in tags:
                score += 1.4

            # Explicit intent/tag match.
            for tag, weight in preferred.items():
                if tag in tags or tag in place.get("category", ""):
                    score += weight
            score += sum(0.55 for tag in p.style_tags if tag in tags)
            if self._matches_any(place, p.must_have):
                score += 4.5
            score -= self._avoid_penalty(place, p)

            # 4-6h task should avoid full-day/far attractions unless explicitly asked.
            if p.window_hours <= 6 and place.get("duration_min", 0) >= 240 and not self._matches_any(place, p.must_have):
                score -= 4.0
            # If user asks for a recognizable Shanghai opener, avoid very generic local food-only stops as primary.
            if p.main_intent == "landmark" and place.get("category") in ["餐饮街区", "购物"]:
                score -= 1.2
            # Distance from start should matter more for short windows/low-energy prompts.
            route_minutes = self._fast_route_minutes(p.start_area, place.get("area", ""))
            route_penalty = route_minutes / (18 if p.fitness_limit or p.window_hours <= 4.5 else 28)
            score -= min(2.8, route_penalty)
            scored.append((score, place))

        scored.sort(key=lambda x: x[0], reverse=True)
        # Keep close top candidates diversified, then append the rest by score.
        best = scored[0][0] if scored else 0
        top = [(score + self._stable_jitter(p, "primary_choose", item.get("id", ""), 0.45), item) for score, item in scored[:10] if best - score <= 2.2]
        top_ids = {item.get("id") for _, item in top}
        top.sort(key=lambda x: x[0], reverse=True)
        rest = [(score, item) for score, item in scored if item.get("id") not in top_ids]
        return [x[1] for x in top + rest]

    def _select_primary_place(self, candidates: List[Dict[str, Any]], p: UserProfile) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]], Dict[str, Any]]:
        if not candidates:
            return None, None, {}
        start_slot = p.start_time
        checks: List[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]] = []
        with ThreadPoolExecutor(max_workers=8) as ex:
            futures = {}
            for place in candidates[:8]:
                futures[ex.submit(self.api.check_ticket, place["id"], p.date, p.party_size, start_slot)] = ("ticket", place)
                futures[ex.submit(self.api.route_eta, p.start_area, place["area"])] = ("route", place)
            temp: Dict[str, Dict[str, Any]] = {}
            for fut in as_completed(futures):
                kind, place = futures[fut]
                result = fut.result()
                key = place["id"]
                temp.setdefault(key, {"place": place})[kind] = result
        # add tool logs after parallel calls
        for data in temp.values():
            self.runner.run("check_ticket", lambda **kw: kw["result"], result=data.get("ticket", {}))
            self.runner.run("route_eta", lambda **kw: kw["result"], result=data.get("route", {}))
        # Preserve ranking order after parallel calls; do not let faster futures decide the plan.
        for place in candidates[:8]:
            data = temp.get(place["id"], {"place": place})
            ticket = data.get("ticket", {})
            route = data.get("route", {})
            # Time feasibility check
            arr = add_minutes(p.start_time, route.get("minutes", 20))
            planned_duration = min(max(place.get("duration_min", 120), 110), int(p.window_hours * 60 * 0.50))
            end = add_minutes(arr, planned_duration)
            open_ok = overlap_open(arr, end, place.get("open", "00:00"), place.get("last_entry", place.get("close", "23:59")))
            if ticket.get("available") and open_ok:
                return place, ticket, route
            checks.append((place, ticket, route))
        # Return the best failed one so caller can report exception.
        place, ticket, route = checks[0]
        return place, ticket, route

    def _infer_meal_time(self, start_time: str, window_hours: float) -> str:
        s = hm_to_minutes(start_time)
        e = s + int(window_hours * 60)
        if s <= 11 * 60 <= e:
            return "11:30"
        if s <= 12 * 60 + 30 <= e:
            return "12:30"
        if 13 * 60 <= s <= 16 * 60 and e >= 18 * 60:
            return "16:30"
        if s <= 17 * 60 + 30 <= e:
            return "17:30"
        if s <= 18 * 60 + 30 <= e:
            return "18:30"
        if s <= 19 * 60 + 30 <= e:
            return "19:30"
        return minutes_to_hm(min(e - 90, max(s + 120, 12 * 60)))

    def _select_restaurant(self, primary: Dict[str, Any], p: UserProfile, meal_time: str) -> Tuple[Dict[str, Any], Dict[str, Any], List[str]]:
        tags: List[str] = []
        if p.relation == "亲子":
            tags.extend(["亲子", "不辣"])
        if p.relation == "朋友":
            tags.extend(["朋友", "聚餐"])
        if p.relation == "情侣":
            tags.extend(["情侣", "拍照"])
        if p.senior:
            tags.extend(["长辈", "不辣"])
        if p.avoid_spicy:
            tags.extend(["不辣", "可不辣", "清淡"])
        if p.food_preference != "不限":
            tags.append(p.food_preference)
        tags.extend(p.food_tags)
        tags = list(dict.fromkeys(tags))

        restaurants = self.runner.run(
            "search_restaurants",
            self.api.search_restaurants,
            area=primary["area"],
            tags=tags,
            party_size=p.party_size,
            budget_per_person=p.budget_per_person,
            avoid_spicy=p.avoid_spicy,
            limit=80,
        ).get("items", [])
        # Include the full DB as fallback so niche/food-specific prompts can beat
        # old API defaults even if they were not in its first page.
        by_id = {r["id"]: r for r in restaurants}
        for r in self.db.get("restaurants", []):
            by_id.setdefault(r["id"], r)
        restaurants = list(by_id.values())

        scored: List[Tuple[float, Dict[str, Any]]] = []
        for r in restaurants:
            score = r.get("rating", 0)
            score += self._stable_jitter(p, "restaurant_rank", r.get("id", ""), 0.30)
            if r.get("area") == primary.get("area"):
                score += 2.0
            elif r.get("district") == primary.get("district"):
                score += 1.2
            route_min = self._fast_route_minutes(primary.get("area", ""), r.get("area", ""))
            score -= min(2.5, route_min / (16 if p.fitness_limit else 25))
            score += sum(1.15 for t in tags if t in r.get("tags", []) or t == r.get("cuisine"))
            score += sum(1.0 for t in p.food_tags if t in r.get("tags", []) or t in r.get("cuisine", ""))

            if r.get("avg_price", 999) <= p.budget_per_person:
                score += 1.0
                if p.strict_budget and r.get("avg_price", 999) <= p.budget_per_person * 0.85:
                    score += 0.6
            else:
                over = r.get("avg_price", 0) - p.budget_per_person
                score -= min(5.0 if p.strict_budget else 2.8, over / (45 if p.strict_budget else 90))
            if p.avoid_spicy and r.get("spicy", 0) > 0.45:
                score -= 4.0
            if p.relation == "亲子":
                score += r.get("child_friendly", 0) * 1.6
            if p.senior:
                score += r.get("senior_friendly", 0) * 1.8
            if p.party_size >= 5 and "包间" in r.get("tags", []):
                score += 0.9
            if p.prefer_chat and any(t in r.get("tags", []) for t in ["聊天", "咖啡", "下午茶", "商场"]):
                score += 0.9

            queue = r.get("queue_min", 0)
            if p.queue_sensitive:
                max_q = p.max_queue_min or 25
                if queue > max_q:
                    score -= 4.5 + (queue - max_q) / 10
                else:
                    score += 1.4
            else:
                score -= queue / 70
            score -= self._avoid_penalty(r, p)
            if self._matches_any(r, p.must_have):
                score += 3.0
            scored.append((score, r))

        scored.sort(key=lambda x: x[0], reverse=True)
        # Deterministically diversify among close candidates, then check seats.
        best = scored[0][0] if scored else 0
        close = [(score + self._stable_jitter(p, "restaurant_choose", r.get("id", ""), 0.45), r) for score, r in scored[:12] if best - score <= 2.0]
        close.sort(key=lambda x: x[0], reverse=True)
        ordered = [r for _, r in close] + [r for _, r in scored if r.get("id") not in {x[1].get("id") for x in close}]
        backups = [r["name"] for r in ordered[1:8]]
        first_failed = None
        for r in ordered:
            # If user explicitly asked for short queue, avoid checking very long queue
            # unless no better candidates exist.
            if p.queue_sensitive and r.get("queue_min", 0) > (p.max_queue_min or 25) + 20 and len(ordered) > 3:
                continue
            table = self.runner.run("check_table", self.api.check_table, restaurant_id=r["id"], date=p.date, party_size=p.party_size, time_slot=meal_time)
            if table.get("available"):
                return r, table, backups
            first_failed = table
        # Last resort: return the highest-scored restaurant even if table check failed.
        return ordered[0], first_failed or {}, backups

    def _select_after_activity(self, primary: Dict[str, Any], restaurant: Dict[str, Any], p: UserProfile, candidates: List[Dict[str, Any]]) -> Dict[str, Any]:
        # Prefer nearby, free/low-friction, short duration, and the user's explicit
        # after-meal intent. Unlike the old version, "饭后咖啡/夜景/散步/小众"
        # directly changes the score.
        meal_end_min = hm_to_minutes(self._infer_meal_time(p.start_time, p.window_hours)) + 75
        evening = meal_end_min >= 17 * 60 + 30 or p.after_intent in ["night_view", "bar"] or "夜景" in p.after_tags
        after_intent_weights = {
            "night_view": {"夜景": 3.2, "城市景观": 1.5, "免费": 0.5},
            "walk": {"城市漫步": 2.8, "城市景观": 1.4, "免费": 0.9, "历史风情": 0.8},
            "cafe": {"咖啡": 3.2, "书店": 2.0, "文艺": 1.5, "商业街区": 0.8},
            "shopping": {"购物": 3.0, "商业街区": 2.0, "室内": 0.8},
            "bar": {"夜生活": 3.0, "餐酒吧": 2.2, "咖啡": 0.6},
            "art": {"艺术": 3.0, "文化体验": 1.3, "室内": 0.8},
            "quiet": {"小众": 3.0, "文艺": 1.3, "书店": 1.0, "咖啡": 0.8},
            "auto": {},
        }
        weights = after_intent_weights.get(p.after_intent, {})
        scored: List[Tuple[float, Dict[str, Any]]] = []
        for place in self.db["places"]:
            if place["id"] == primary["id"]:
                continue
            tags = place.get("tags", [])
            score = place.get("rating", 0)
            score += self._stable_jitter(p, "after_rank", place.get("id", ""), 0.35)
            if place.get("area") == restaurant.get("area"):
                score += 2.2
            elif place.get("district") == restaurant.get("district"):
                score += 1.2
            # Short, low-friction activities are better after eating.
            if place.get("duration_min", 999) <= 100:
                score += 1.2
            elif place.get("duration_min", 999) >= 180:
                score -= 1.4
            if place.get("ticket_price", 0) == 0:
                score += 0.6
            if place.get("booking_required"):
                score -= 0.8
            if evening and "夜景" in tags:
                score += 1.6
            for tag, weight in weights.items():
                if tag in tags or tag in place.get("category", "") or tag in place.get("description", ""):
                    score += weight
            score += sum(0.95 for tag in p.after_tags if tag in tags or tag in place.get("category", ""))
            if p.fitness_limit:
                score += 1.0 if place.get("difficulty") == "低" else -2.5
            if p.prefer_indoor and place.get("indoor"):
                score += 0.8
            if p.crowd_sensitive or p.prefer_niche:
                score -= place.get("crowd_index", 0.5) * 2.2
                if "小众" in tags:
                    score += 1.2
            score -= self._avoid_penalty(place, p)
            # Do not repeat the same area unless proximity is explicitly useful.
            if place.get("area") == primary.get("area") and p.after_intent not in ["walk", "night_view"]:
                score -= 0.9
            route_min = self._fast_route_minutes(restaurant.get("area", primary["area"]), place["area"])
            score -= min(3.0, route_min / (14 if p.fitness_limit else 23))
            scored.append((score, place))

        selected = self._choose_from_scored(scored, p, "after_choose", top_k=6)
        return selected or sorted(scored, key=lambda x: x[0], reverse=True)[0][1]

    # -------------------- Schedule and repair --------------------
    def _build_schedule(self, p: UserProfile, primary: Dict[str, Any], restaurant: Dict[str, Any], after: Dict[str, Any], meal_time: str) -> Tuple[List[PlanItem], int, List[str]]:
        warnings: List[str] = []
        cur = p.start_time
        route1 = self.runner.run("route_eta", self.api.route_eta, from_area=p.start_area, to_area=primary["area"])
        cur = add_minutes(cur, route1.get("minutes", 20))
        play_duration = min(max(primary.get("duration_min", 120), 110), 150 if p.window_hours >= 5 else 110)
        # leave enough time for meal and after
        latest_primary_end = hm_to_minutes(p.start_time) + int(p.window_hours * 60) - 160
        if hm_to_minutes(cur) + play_duration > latest_primary_end:
            play_duration = max(60, latest_primary_end - hm_to_minutes(cur))
        primary_start, primary_end = cur, add_minutes(cur, play_duration)

        route2 = self.runner.run("route_eta", self.api.route_eta, from_area=primary["area"], to_area=restaurant["area"])
        meal_start = max(hm_to_minutes(meal_time), hm_to_minutes(primary_end) + route2.get("minutes", 15))
        meal_start_hm = minutes_to_hm(meal_start)
        meal_duration = 75 if p.party_size <= 4 else 90
        meal_end_hm = minutes_to_hm(meal_start + meal_duration)

        route3 = self.runner.run("route_eta", self.api.route_eta, from_area=restaurant["area"], to_area=after["area"])
        after_start = add_minutes(meal_end_hm, route3.get("minutes", 15))
        after_duration = min(after.get("duration_min", 80), 80)
        after_end = add_minutes(after_start, after_duration)
        route_minutes = route1.get("minutes", 0) + route2.get("minutes", 0) + route3.get("minutes", 0)

        total_end = hm_to_minutes(p.start_time) + int(p.window_hours * 60)
        if hm_to_minutes(after_end) > total_end:
            warnings.append("时间冲突：原计划超出窗口，已进入压缩修复。")
        for place, s, e in [(primary, primary_start, primary_end), (after, after_start, after_end)]:
            if not overlap_open(s, e, place.get("open", "00:00"), place.get("close", "23:59")):
                warnings.append(f"开放时间风险：{place['name']} 在 {s}-{e} 可能不可入场，建议确认。")
        items = [
            PlanItem(
                title="主体验",
                place_id=primary["id"],
                place_name=primary["name"],
                area=primary["area"],
                start=primary_start,
                end=primary_end,
                duration_min=play_duration,
                kind=primary["category"],
                reason=primary.get("description", ""),
                action_required=primary.get("booking_required", False),
                price=primary.get("ticket_price", 0) * p.party_size,
            ),
            PlanItem(
                title="吃饭/排队规避",
                place_id=restaurant["id"],
                place_name=restaurant["name"],
                area=restaurant["area"],
                start=meal_start_hm,
                end=meal_end_hm,
                duration_min=meal_duration,
                kind=restaurant["cuisine"],
                reason=f"靠近{primary['area']}，人均约¥{restaurant.get('avg_price')}，评分{restaurant.get('rating')}，适合{p.relation}。",
                action_required=True,
                price=restaurant.get("avg_price", 0) * p.party_size,
            ),
            PlanItem(
                title="饭后收尾",
                place_id=after["id"],
                place_name=after["name"],
                area=after["area"],
                start=after_start,
                end=after_end,
                duration_min=after_duration,
                kind=after["category"],
                reason=after.get("description", ""),
                action_required=after.get("booking_required", False),
                price=after.get("ticket_price", 0) * p.party_size,
            ),
        ]
        return items, route_minutes, warnings

    def _repair_time_conflict(self, p: UserProfile, primary: Dict[str, Any], restaurant: Dict[str, Any], after: Dict[str, Any], meal_time: str) -> Tuple[List[PlanItem], int, List[str]]:
        items, route_minutes, _ = self._build_schedule(p, primary, restaurant, after, meal_time)
        total_end = hm_to_minutes(p.start_time) + int(p.window_hours * 60)
        repaired: List[str] = []
        # Compress main and after activities.
        if hm_to_minutes(items[-1].end) > total_end:
            overflow = hm_to_minutes(items[-1].end) - total_end
            cut_after = min(overflow, max(0, items[-1].duration_min - 35))
            items[-1].duration_min -= cut_after
            items[-1].end = add_minutes(items[-1].start, items[-1].duration_min)
            if cut_after:
                repaired.append(f"时间冲突修复：饭后项目压缩{cut_after}分钟，保留核心体验。")
        if hm_to_minutes(items[-1].end) > total_end:
            overflow = hm_to_minutes(items[-1].end) - total_end
            cut_main = min(overflow, max(0, items[0].duration_min - 70))
            items[0].duration_min -= cut_main
            items[0].end = add_minutes(items[0].start, items[0].duration_min)
            repaired.append(f"时间冲突修复：主体验压缩{cut_main}分钟，避免超窗。")
        if hm_to_minutes(items[-1].end) > total_end:
            items[-1].backup = items[-1].place_name
            items[-1].place_name = "就近咖啡/江边短散步"
            items[-1].kind = "低风险备选"
            items[-1].duration_min = 35
            items[-1].end = add_minutes(items[-1].start, 35)
            repaired.append("时间冲突修复：饭后项目改为就近低风险备选。")
        return items, route_minutes, repaired

    # -------------------- Output helpers --------------------
    def _make_actions(self, p: UserProfile, primary: Dict[str, Any], restaurant: Dict[str, Any], after: Dict[str, Any], items: List[PlanItem], meal_time: str) -> List[ExecutableAction]:
        actions: List[ExecutableAction] = []
        by_id = {x.place_id: x for x in items}
        if primary.get("booking_required"):
            actions.append(ExecutableAction(
                action_id="A1",
                label=f"锁定 {primary['name']} 门票 × {p.party_size}",
                tool="reserve_ticket",
                payload={"place_id": primary["id"], "date": p.date, "count": p.party_size, "time_slot": by_id.get(primary["id"], items[0]).start},
                risk="中" if primary.get("ticket_capacity", 999) < 80 else "低",
            ))
        actions.append(ExecutableAction(
            action_id="A2",
            label=f"预订 {restaurant['name']} {meal_time} 餐位 × {p.party_size}",
            tool="reserve_table",
            payload={"restaurant_id": restaurant["id"], "date": p.date, "party_size": p.party_size, "time_slot": meal_time},
            risk="中" if restaurant.get("queue_min", 0) > 30 else "低",
        ))
        if after.get("booking_required"):
            actions.append(ExecutableAction(
                action_id="A3",
                label=f"锁定饭后项目 {after['name']} 门票 × {p.party_size}",
                tool="reserve_ticket",
                payload={"place_id": after["id"], "date": p.date, "count": p.party_size, "time_slot": items[-1].start},
                risk="低",
            ))
        actions.append(ExecutableAction(
            action_id="A4",
            label="生成同行人确认卡片并发送",
            tool="notify",
            payload={"channel": "微信群/短信Mock", "recipients": self._default_participants(p), "text": "请确认本次周末出游方案"},
            risk="低",
        ))
        actions.append(ExecutableAction(
            action_id="A5",
            label="创建总订单/日程草稿",
            tool="create_order",
            payload={"action_type": "local_trip_bundle", "items": [x.place_name for x in items]},
            risk="低",
        ))
        return actions

    def execute_action(self, action: ExecutableAction) -> Dict[str, Any]:
        if action.tool == "reserve_ticket":
            return self.runner.run("reserve_ticket", self.api.reserve_ticket, **action.payload)
        if action.tool == "reserve_table":
            return self.runner.run("reserve_table", self.api.reserve_table, **action.payload)
        if action.tool == "notify":
            return self.runner.run("notify", self.api.notify, **action.payload)
        if action.tool == "create_order":
            return self.runner.run("create_order", self.api.create_order, **action.payload)
        return {"ok": False, "message": f"Unknown tool: {action.tool}"}

    def execute_all(self, actions: List[ExecutableAction]) -> List[Dict[str, Any]]:
        results = []
        for action in actions:
            result = self.execute_action(action)
            action.status = "已完成" if result.get("ok") else "失败"
            results.append({"action": action.label, "result": result})
        return results

    def _estimate_cost(self, p: UserProfile, primary: Dict[str, Any], restaurant: Dict[str, Any], after: Dict[str, Any]) -> int:
        return int((primary.get("ticket_price", 0) + restaurant.get("avg_price", 0) + after.get("ticket_price", 0)) * p.party_size)

    def _make_warnings(self, p: UserProfile, weather: Dict[str, Any], primary: Dict[str, Any], restaurant: Dict[str, Any], after: Dict[str, Any]) -> List[str]:
        warnings = []
        if weather.get("rain_prob", 0) > 0.55:
            warnings.append(f"天气提示：{weather['condition']}，已优先选择室内/低步行方案。")
        if primary.get("crowd_index", 0) > 0.75:
            warnings.append(f"排队提示：{primary['name']} 周末热度高，建议提前锁票并错峰。")
        if restaurant.get("queue_min", 0) > 30:
            warnings.append(f"餐位提示：{restaurant['name']} 平均等位约{restaurant['queue_min']}分钟，已加入订座动作。")
        if p.fitness_limit or p.senior:
            warnings.append("体力提示：路线已控制为低强度；若临时疲劳，可跳过饭后项目。")
        if p.avoid_spicy:
            warnings.append("口味提示：已规避高辣餐厅，仍建议下单时备注少辣/不辣。")
        return warnings

    def _default_summary(self, p: UserProfile, primary: Dict[str, Any], restaurant: Dict[str, Any], after: Dict[str, Any], weather: Dict[str, Any]) -> str:
        return (
            f"已根据“{p.raw_goal[:36]}”生成可执行方案：以{primary['name']}作为主体验，"
            f"用{restaurant['name']}解决吃饭和排队风险，饭后用{after['name']}收尾。"
            f"路线控制在约{p.window_hours:g}小时内，天气为{weather.get('condition')}，预算约¥{self._estimate_cost(p, primary, restaurant, after)}。"
        )

    def _share_text(self, p: UserProfile, items: List[PlanItem], total_cost: int, warnings: List[str]) -> str:
        lines = [f"【{p.city}{p.relation}出游确认】{p.date} {p.start_time}出发，预计{p.window_hours:g}小时，人均预算约¥{max(1, total_cost // max(1, p.party_size))}"]
        for i, item in enumerate(items, 1):
            lines.append(f"{i}. {item.start}-{item.end} {item.place_name}（{item.area}｜{item.kind}）")
        if warnings:
            lines.append("提醒：" + "；".join(warnings[:2]))
        lines.append("请回复：OK / 想少走路 / 换餐厅。")
        return "\n".join(lines)

    def _scorecard(self, items: List[PlanItem], generation_seconds: float, route_minutes: int, exceptions: List[str]) -> Dict[str, Any]:
        tool_max = max([c.latency_ms for c in self.runner.calls] or [0]) / 1000
        return {
            "生成耗时": f"{generation_seconds}s / 目标<30s",
            "单工具最大耗时": f"{tool_max:.2f}s / 目标<3s",
            "端到端可执行": "是，含订票/订座/通知/订单Mock动作",
            "覆盖链路": "玩→吃→饭后→分享→下单",
            "异常处理数": len(exceptions),
            "总交通时间": f"约{route_minutes}分钟",
            "计划项数量": len(items),
        }

    def _default_participants(self, p: UserProfile) -> List[str]:
        if p.relation == "亲子":
            return ["我", "伴侣", "孩子"]
        if p.relation == "情侣":
            return ["我", "TA"]
        if p.relation == "老人同行":
            return ["我", "父母/长辈"]
        return ["我", "朋友A", "朋友B", "朋友C"][: max(2, min(p.party_size, 4))]
