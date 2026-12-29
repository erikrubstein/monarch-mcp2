from __future__ import annotations

from dataclasses import replace
from unittest.mock import Mock

import monarch_api as api
import pytest
from mcp.server.fastmcp.exceptions import ToolError
from monarch_api import Goal

from monarch_mcp.groups import goals


def test_list_goals_loads_session(monkeypatch, tmp_path) -> None:
    session_path = tmp_path / "session.json"
    session_path.write_text(
        '{"token":"token-123","token_expiration":null,"user_id":"user-123","email":"person@example.com"}',
        encoding="utf-8",
    )

    def fake_list_goals(session, *, include_archived=False):
        assert session.token == "token-123"
        assert include_archived is True
        return [Goal(id="goal-1", name="Emergency")]

    monkeypatch.setattr(goals, "api_list_goals", fake_list_goals)

    result = goals.list_goals(
        include_archived=True,
        session_path=str(session_path),
    )

    assert result[0]["id"] == "goal-1"
    assert result[0]["name"] == "Emergency"


@pytest.mark.anyio
async def test_preview_is_read_only_and_save_recalculates(call_tool, monkeypatch) -> None:
    plan = api.DebtPaydownPlan(
        method=api.DebtPaydownMethod.AVALANCHE,
        baseline_interest=80,
        projected_interest=30,
        accounts=[api.DebtPaydownAccount(id="a", name="Card", is_projected=True)],
    )
    refreshed = replace(plan, projected_interest=35)
    preview = Mock(side_effect=[plan, refreshed])
    save = Mock(return_value=True)
    monkeypatch.setattr(goals, "api_get_debt_paydown_plan", preview)
    monkeypatch.setattr(goals, "api_save_debt_paydown_plan_to_budget", save)
    args = {"method": "avalanche", "additional_one_time_payment": 100}
    result = await call_tool("goals_get_debt_paydown_plan", **args)
    assert result["interest_saved"] == 50
    assert "missing_details" in result["accounts"][0]
    save.assert_not_called()
    result = await call_tool("goals_save_debt_paydown_plan_to_budget", **args, account_ids=["a"])
    assert result == {"saved": True}
    assert preview.call_args.kwargs == {**args, "additional_monthly_payment": None}
    assert save.call_args.args[1] is refreshed and save.call_args.kwargs["account_ids"] == ["a"]


@pytest.mark.anyio
async def test_debt_is_not_a_savings_goal_type(call_tool) -> None:
    with pytest.raises(ToolError, match="goal_type"):
        await call_tool("goals_create_goal", name="Card", goal_type="debt")
