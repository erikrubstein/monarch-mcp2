from __future__ import annotations

import inspect
from dataclasses import fields

import monarch_api as api
import pytest
from monarch_api import Account

from monarch_mcp.groups import accounts
from monarch_mcp.output import SUMMARY_FUNCTIONS
from monarch_mcp.server import create_mcp


@pytest.mark.anyio
async def test_server_covers_public_api() -> None:
    mcp = create_mcp()

    tools = await mcp.list_tools()
    resources = await mcp.list_resources()

    expected = {
        f"{func.__module__.split('.')[-1]}_{name}"
        for module in (api, api.recurring_legacy)
        for name, func in inspect.getmembers(module, inspect.isfunction)
        if name in module.__all__ and not func.__module__.endswith(".common")
    }
    assert {tool.name for tool in tools} == expected == set(SUMMARY_FUNCTIONS)
    assert {str(resource.uri) for resource in resources} == set()


@pytest.mark.anyio
async def test_server_registers_tool_metadata() -> None:
    mcp = create_mcp()

    tools = await mcp.list_tools()

    assert all(tool.description for tool in tools)
    assert all(tool.annotations for tool in tools)
    assert all(
        not tool.annotations.readOnlyHint for tool in tools if " This may " in tool.description
    )

    by_name = {tool.name: tool for tool in tools}
    assert by_name["accounts_list_accounts"].annotations.readOnlyHint is True
    assert by_name["goals_get_debt_paydown_plan"].annotations.readOnlyHint is True
    save = by_name["goals_save_debt_paydown_plan_to_budget"]
    assert save.annotations.readOnlyHint is False
    assert "excludes" in save.description
    assert by_name["accounts_delete_account_group"].annotations.destructiveHint is True
    assert by_name["recurring_skip_recurring_occurrence"].annotations.readOnlyHint is False
    assert "Legacy" in by_name["recurring_legacy_create_recurring_stream"].description
    assert "Recurring 2.0" in by_name["recurring_create_recurring_stream"].description
    assert by_name["auth_load_session"].annotations.readOnlyHint is True
    assert by_name["transactions_delete_transaction"].annotations.destructiveHint is True
    assert by_name["budget_clear_budget"].annotations.destructiveHint is True
    assert by_name["transactions_update_transaction"].annotations.readOnlyHint is False


@pytest.mark.anyio
async def test_server_exposes_typed_input_schemas() -> None:
    mcp = create_mcp()

    tools = await mcp.list_tools()
    by_name = {tool.name: tool for tool in tools}

    transaction_schema = by_name["transactions_list_transactions"].inputSchema
    transaction_filter = transaction_schema["$defs"]["TransactionFilterInput"]
    assert transaction_filter["additionalProperties"] is False
    assert set(transaction_filter["properties"]) == {f.name for f in fields(api.TransactionFilter)}
    recurring_schema = by_name["recurring_list_recurring_streams"].inputSchema
    assert set(recurring_schema["$defs"]["RecurringFilterInput"]["properties"]) == {
        f.name for f in fields(api.RecurringFilter)
    }
    summary_schema = by_name["recurring_get_recurring_summary"].inputSchema
    summary_fields = summary_schema["$defs"]["RecurringSummaryFilterInput"]["properties"]
    assert "recurring_ids" not in summary_fields and "needs_review" not in summary_fields
    assert "review_status" not in transaction_filter["properties"]
    assert transaction_schema["properties"]["sort"]["enum"] == [
        "date",
        "inverse_date",
        "amount",
        "inverse_amount",
    ]

    merchant_schema = by_name["merchants_list_merchants"].inputSchema
    assert merchant_schema["properties"]["sort"]["enum"] == [
        "NAME",
        "TRANSACTION_COUNT",
    ]

    receipt_schema = by_name["receipts_update_receipt"].inputSchema
    line_item = receipt_schema["$defs"]["ReceiptLineItemUpdateInput"]
    assert line_item["additionalProperties"] is False
    assert line_item["required"] == ["line_item_id"]

    receipt_list_schema = by_name["receipts_list_receipts"].inputSchema
    receipt_filter = receipt_list_schema["$defs"]["ReceiptFilterInput"]
    source_schema = receipt_filter["properties"]["source"]
    assert source_schema["anyOf"][0]["enum"] == ["upload", "email"]


@pytest.mark.anyio
async def test_server_exposes_output_controls() -> None:
    mcp = create_mcp()

    tools = await mcp.list_tools()
    by_name = {tool.name: tool for tool in tools}

    schema = by_name["accounts_list_accounts"].inputSchema
    assert schema["properties"]["output_mode"]["enum"] == ["summary", "full", "raw"]
    assert schema["properties"]["output_mode"]["default"] == "summary"
    assert "fields" in schema["properties"]
    assert by_name["accounts_list_accounts"].outputSchema is None


@pytest.mark.anyio
async def test_tool_output_modes(monkeypatch, tmp_path) -> None:
    session_path = tmp_path / "session.json"
    session_path.write_text(
        '{"token":"token-123","token_expiration":null,"user_id":"user-123","email":"person@example.com"}',
        encoding="utf-8",
    )

    def fake_list_accounts(session, *, filters=None):
        assert session.token == "token-123"
        return [
            Account(
                id="account-1",
                display_name="Checking",
                balance=100.0,
                raw={"logo": "large-payload"},
            )
        ]

    monkeypatch.setattr(accounts, "api_list_accounts", fake_list_accounts)
    mcp = create_mcp()

    summary = await mcp._tool_manager.call_tool(
        "accounts_list_accounts",
        {"session_path": str(session_path)},
        convert_result=False,
    )
    assert summary == [
        {
            "id": "account-1",
            "name": "Checking",
            "type": None,
            "subtype": None,
            "institution": None,
            "balance": "$100.00",
            "net_worth": "",
            "hidden": "",
        }
    ]

    full = await mcp._tool_manager.call_tool(
        "accounts_list_accounts",
        {"session_path": str(session_path), "output_mode": "full"},
        convert_result=False,
    )
    assert full[0]["display_name"] == "Checking"
    assert "raw" not in full[0]

    raw = await mcp._tool_manager.call_tool(
        "accounts_list_accounts",
        {"session_path": str(session_path), "output_mode": "raw"},
        convert_result=False,
    )
    assert raw[0]["raw"] == {"logo": "large-payload"}

    projected = await mcp._tool_manager.call_tool(
        "accounts_list_accounts",
        {
            "session_path": str(session_path),
            "output_mode": "raw",
            "fields": ["id", "raw.logo"],
        },
        convert_result=False,
    )
    assert projected == [{"id": "account-1", "raw.logo": "large-payload"}]
