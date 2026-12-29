from __future__ import annotations

from unittest.mock import Mock

import monarch_api as api
import pytest
from monarch_api import BudgetSettings

from monarch_mcp.groups import budget


def test_get_budget_settings_loads_session(monkeypatch, tmp_path) -> None:
    session_path = tmp_path / "session.json"
    session_path.write_text(
        '{"token":"token-123","token_expiration":null,"user_id":"user-123","email":"person@example.com"}',
        encoding="utf-8",
    )

    def fake_get_budget_settings(session):
        assert session.token == "token-123"
        return BudgetSettings(apply_to_future_months_default=True)

    monkeypatch.setattr(budget, "api_get_budget_settings", fake_get_budget_settings)

    result = budget.get_budget_settings(session_path=str(session_path))

    assert result["apply_to_future_months_default"] is True


@pytest.mark.anyio
async def test_paydown_rows_and_single_month_update(monkeypatch, call_tool) -> None:
    month = "2026-01"
    row = api.BudgetPaydownRow(
        account=api.AccountReference("a", "Card"),
        amounts=[api.BudgetAmount(month, planned_amount=15)],
    )
    data = api.Budget(
        month,
        month,
        paydown=[row],
        categories=[api.BudgetCategoryRow(api.BudgetCategory("c"), amounts=row.amounts)],
        groups=[api.BudgetGroupRow(api.BudgetCategoryGroup("g"), amounts=row.amounts)],
        flex=api.BudgetFlexRow(amounts=row.amounts),
    )
    monkeypatch.setattr(budget, "api_get_budget", Mock(return_value=data))
    result = await call_tool("budget_get_budget", month=month)
    for section in ("paydown", "categories", "groups"):
        assert result[section][0]["planned"] == "$15.00"
    full = await call_tool("budget_get_budget", month=month, output_mode="full")
    assert full["flex"]["amount"]["planned_amount"] == 15
    update = Mock(return_value=True)
    monkeypatch.setattr(budget, "api_set_debt_paydown_budget_amount", update)
    result = await call_tool(
        "budget_set_debt_paydown_budget_amount", account_id="a", month=month, amount=0
    )
    assert result == {"updated": True}
    assert update.call_args.args[1:] == ("a", month, 0)
    assert update.call_args.kwargs["apply_to_future"] is False
