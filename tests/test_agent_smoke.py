from pathlib import Path

from core.agent import LocalSceneAgent


def test_agent_generates_plan():
    root = Path(__file__).resolve().parents[1]
    agent = LocalSceneAgent(root / "data" / "shanghai_scene_db.json")
    result = agent.plan("周六下午2点，从人民广场出发，4个人朋友聚会，玩4-6小时，预算每人300，不吃太辣")
    assert len(result.items) >= 3
    assert len(result.actions) >= 3
    assert result.total_cost > 0
    assert result.scorecard["端到端可执行"].startswith("是")
