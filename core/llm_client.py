from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional

import requests
from dotenv import load_dotenv

load_dotenv()


class OpenAICompatibleClient:
    """Minimal OpenAI-compatible chat client.

    The project works without a model call. When USE_LLM=1 and a valid key exists,
    this class uses the compatible endpoint shown in the screenshots.
    """

    def __init__(self):
        self.api_key = os.getenv("MIMO_API_KEY", "").strip()
        self.base_url = os.getenv("MIMO_BASE_URL", "https://token-plan-cn.xiaomimo.com/v1").rstrip("/")
        self.model = os.getenv("MIMO_MODEL", "MiMo-V2.5-Pro")
        self.enabled = os.getenv("USE_LLM", "0") == "1" and bool(self.api_key) and "replace_" not in self.api_key

    # def chat(self, system: str, user: str, temperature: float = 0.2, timeout: int = 25) -> Optional[str]:
    #     if not self.enabled:
    #         return None
    #     url = f"{self.base_url}/chat/completions"
    #     headers = {
    #         "Authorization": f"Bearer {self.api_key}",
    #         "Content-Type": "application/json",
    #     }
    #     payload: Dict[str, Any] = {
    #         "model": self.model,
    #         "messages": [
    #             {"role": "system", "content": system},
    #             {"role": "user", "content": user},
    #         ],
    #         "temperature": temperature,
    #     }
    #     try:
    #         resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
    #         resp.raise_for_status()
    #         data = resp.json()
    #         return data["choices"][0]["message"]["content"]
    #     except Exception as exc:
    #         return f"[LLM_CALL_FAILED] {exc}"
    def chat(self, system: str, user: str, temperature: float = 0.2, timeout: int = 25) -> Optional[str]:
        if not self.enabled:
            print("[MIMO API] SKIP：USE_LLM未开启或API Key无效，当前使用本地规则引擎")
            return None

        url = f"{self.base_url}/chat/completions"
        masked_key = self.api_key[:8] + "..." + self.api_key[-4:] if self.api_key else "EMPTY"

        print(f"[MIMO API] CALL：正在调用大模型 API")
        print(f"[MIMO API] URL={url}")
        print(f"[MIMO API] MODEL={self.model}")
        print(f"[MIMO API] KEY={masked_key}")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": temperature,
        }

        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
            print(f"[MIMO API] STATUS={resp.status_code}")
            print(f"[MIMO API] RESPONSE={resp.text}")
            resp.raise_for_status()
            data = resp.json()
            print("[MIMO API] SUCCESS：大模型返回成功")
            return data["choices"][0]["message"]["content"]
        except Exception as exc:
            print(f"[MIMO API] FAILED：{exc}")
            return f"[LLM_CALL_FAILED] {exc}"
    def json_extract_profile(self, raw_goal: str) -> Optional[Dict[str, Any]]:
        system = (
            "你是本地出游规划Agent的NLU模块。只输出JSON，不要解释。"
            "字段：city,start_area,date,start_time,window_hours,party_size,relation,budget_per_person,"
            "child_age,fitness_limit,senior,prefer_indoor,prefer_outdoor,avoid_spicy,food_preference,style_tags,must_have,avoid,"
            "main_intent,after_intent,food_tags,after_tags,prefer_niche,crowd_sensitive,queue_sensitive,max_queue_min,strict_budget,prefer_photo,prefer_chat。"
        )
        user = f"从这段用户目标中抽取约束，缺失则用null或空数组：{raw_goal}"
        text = self.chat(system, user, temperature=0.0, timeout=10)
        if not text or text.startswith("[LLM_CALL_FAILED]"):
            return None
        try:
            text = text.strip()
            if text.startswith("```"):
                text = text.strip("`")
                text = text.replace("json", "", 1).strip()
            return json.loads(text)
        except Exception:
            return None

    def polish_plan(self, compact_plan: Dict[str, Any]) -> Optional[str]:
        system = (
            "你是硅谷高级Agent产品经理。将结构化计划润色成简洁、可信、可执行的中文说明。"
            "不要编造不存在的地点或价格。不要超过300字。"
        )
        user = json.dumps(compact_plan, ensure_ascii=False)
        text = self.chat(system, user, temperature=0.3, timeout=20)
        if not text or text.startswith("[LLM_CALL_FAILED]"):
            return None
        return text
