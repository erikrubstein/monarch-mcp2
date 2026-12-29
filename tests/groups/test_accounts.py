from __future__ import annotations

from unittest.mock import Mock

import monarch_api as api
import pytest
from monarch_api import Account, AccountFilter

from monarch_mcp.groups import accounts


def test_account_filter_from_dict() -> None:
    result = accounts.account_filter_from_dict(
        {
            "account_ids": ["account-1"],
            "account_types": ["depository"],
            "account_subtypes": ["checking"],
            "groups": ["asset"],
            "include_hidden": True,
            "include_deleted": False,
        }
    )

    assert isinstance(result, AccountFilter)
    assert result.to_api() == {
        "ids": ["account-1"],
        "accountTypes": ["depository"],
        "accountSubtypes": ["checking"],
        "groups": ["asset"],
        "includeHidden": True,
        "includeDeleted": False,
    }


def test_list_accounts_loads_session_and_serializes(monkeypatch, tmp_path) -> None:
    session_path = tmp_path / "session.json"
    session_path.write_text(
        '{"token":"token-123","token_expiration":null,"user_id":"user-123","email":"person@example.com"}',
        encoding="utf-8",
    )

    def fake_list_accounts(session, *, filters=None):
        assert session.token == "token-123"
        assert filters.account_ids == ["account-1"]
        return [Account(id="account-1", display_name="Checking", balance=100.0)]

    monkeypatch.setattr(accounts, "api_list_accounts", fake_list_accounts)

    result = accounts.list_accounts(
        filters={"account_ids": ["account-1"]},
        session_path=str(session_path),
    )

    assert result == [
        {
            "id": "account-1",
            "display_name": "Checking",
            "balance": 100.0,
            "notes": None,
            "is_liability": None,
            "apr": None,
            "interest_rate": None,
            "minimum_payment": None,
            "planned_payment": None,
            "exclude_from_debt_paydown": None,
            "skip_paydown_budget": None,
            "current_balance": None,
            "last_updated_at": None,
            "type": None,
            "subtype": None,
            "institution": None,
            "owner": None,
            "is_asset": None,
            "is_manual": None,
            "is_hidden": None,
            "sync_disabled": None,
            "include_in_net_worth": None,
            "logo_url": None,
            "icon": None,
        }
    ]


@pytest.mark.anyio
async def test_edit_account_debt_fields_and_clear_notes(call_tool, monkeypatch) -> None:
    update = Mock(
        return_value=Account(id="a", display_name="Card", notes="", is_liability=True, apr=0)
    )
    monkeypatch.setattr(accounts, "api_update_account", update)
    result = await call_tool(
        "accounts_update_account",
        account_id="a",
        notes="",
        apr=0,
        planned_payment=80,
        minimum_payment=40,
        exclude_from_debt_paydown=False,
        skip_paydown_budget=True,
    )
    assert result["notes"] == "" and result["apr"] == 0
    values = update.call_args.kwargs
    assert values["notes"] == "" and values["apr"] == 0
    assert values["planned_payment"] == 80 and values["minimum_payment"] == 40
    assert values["exclude_from_debt_paydown"] is False and values["skip_paydown_budget"] is True


@pytest.mark.anyio
async def test_custom_group_actions(call_tool, monkeypatch) -> None:
    group = api.AccountGroup(
        id="g", name="Cards", position=0, account_ids=["a"], raw={"other": True}
    )
    actions = {
        "create_account_group": ({"name": "Cards"}, group),
        "rename_account_group": ({"group_id": "g", "name": "Cards"}, group),
        "move_account_to_group": ({"account_id": "a", "group_id": "g", "position": 0}, [group]),
        "reorder_account_groups": ({"group_ids": ["g"]}, [group]),
        "delete_account_group": ({"group_id": "g"}, True),
    }
    for action, (args, response) in actions.items():
        change = Mock(return_value=response)
        monkeypatch.setattr(accounts, f"api_{action}", change)
        result = await call_tool(f"accounts_{action}", **args)
        change.assert_called_once()
        if action == "delete_account_group":
            assert result == {"deleted": True}
        else:
            row = result[0] if isinstance(response, list) else result
            assert row["account_ids"] == ["a"] and "raw" not in row
    move = Mock(return_value=[])
    monkeypatch.setattr(accounts, "api_move_account_to_group", move)
    await call_tool("accounts_move_account_to_group", account_id="a", group_id=None)
    assert move.call_args.args[1:] == ("a", None)
