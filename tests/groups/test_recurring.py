from __future__ import annotations

from unittest.mock import Mock

import monarch_api as api
import pytest
from mcp.server.fastmcp.exceptions import ToolError
from monarch_api import RecurringStream

from monarch_mcp.groups import recurring


def test_list_recurring_streams_maps_filter(monkeypatch, tmp_path) -> None:
    session_path = tmp_path / "session.json"
    session_path.write_text(
        '{"token":"token-123","token_expiration":null,"user_id":"user-123","email":"person@example.com"}',
        encoding="utf-8",
    )

    def fake_list_recurring_streams(
        session,
        *,
        filters=None,
        include_inactive=False,
        include_transfers=True,
    ):
        assert session.token == "token-123"
        assert filters.merchant_ids == ["merchant-1"]
        assert include_inactive is True
        assert include_transfers is True
        return [RecurringStream(id="recurring-1", name="Rent")]

    monkeypatch.setattr(
        recurring,
        "api_list_recurring_streams",
        fake_list_recurring_streams,
    )

    result = recurring.list_recurring_streams(
        filters={"merchant_ids": ["merchant-1"]},
        include_inactive=True,
        session_path=str(session_path),
    )

    assert result[0]["id"] == "recurring-1"
    assert result[0]["name"] == "Rent"


@pytest.mark.anyio
async def test_independent_stream_actions(call_tool, monkeypatch) -> None:
    stream = RecurringStream(id="new", name="Gym", is_active=True, is_new=True)
    create = Mock(return_value=stream)
    monkeypatch.setattr(recurring, "api_create_recurring_stream", create)
    result = await call_tool(
        "recurring_create_recurring_stream",
        merchant_id="m",
        transaction_ids=["x", "y"],
        amount=-12,
        next_date="2026-01-01",
        cadence_interval=3,
        cadence_unit="week",
    )
    assert result["needs_review"] is True
    assert create.call_args.kwargs["transaction_ids"] == ["x", "y"]
    assert create.call_args.kwargs["amount"] == -12
    assert create.call_args.kwargs["cadence_unit"] == "week"
    assert create.call_args.kwargs["cadence_interval"] == 3
    update = Mock(return_value=stream)
    monkeypatch.setattr(recurring, "api_update_recurring_stream", update)
    result = await call_tool(
        "recurring_update_recurring_stream", recurring_id="old", frequency="biweekly"
    )
    assert result["id"] == "new" and update.call_args.kwargs["is_active"] is None
    for name, key in (
        ("confirm_recurring_stream", "confirmed"),
        ("skip_recurring_occurrence", "skipped"),
        ("unskip_recurring_occurrence", "unskipped"),
    ):
        action = Mock(return_value=True)
        monkeypatch.setattr(recurring, f"api_{name}", action)
        args = {"recurring_id": "new"}
        if key != "confirmed":
            args["scheduled_date"] = "2026-01-01"
        assert await call_tool(f"recurring_{name}", **args) == {key: True}
        assert action.call_args.args[1:] == tuple(args.values())


@pytest.mark.anyio
async def test_skipped_occurrences_keep_scheduled_date(call_tool, monkeypatch) -> None:
    occurrence = api.RecurringOccurrence(
        recurring_id="s",
        date="2026-01-05",
        scheduled_date="2026-01-03",
        status=api.RecurringOccurrenceStatus.SKIPPED,
    )
    query = Mock(return_value=[occurrence])
    monkeypatch.setattr(recurring, "api_list_recurring_occurrences", query)
    result = await call_tool(
        "recurring_list_recurring_occurrences",
        start_date="2026-01-01",
        end_date="2026-01-31",
        filters={"recurring_ids": ["s"], "statuses": ["upcoming"], "include_jointly_owned": False},
        fields=["scheduled_date", "is_skipped", "is_completed"],
    )
    assert query.call_args.kwargs["filters"].include_jointly_owned is False
    assert result == [{"scheduled_date": "2026-01-03", "is_skipped": True, "is_completed": False}]


@pytest.mark.anyio
async def test_legacy_and_current_schemas_are_distinct(call_tool) -> None:
    with pytest.raises(ToolError, match="is_completed"):
        await call_tool("recurring_list_recurring_streams", filters={"is_completed": False})
    with pytest.raises(ToolError, match="needs_review"):
        await call_tool("recurring_legacy_list_recurring_streams", filters={"needs_review": False})
    with pytest.raises(ToolError, match="needs_review"):
        await call_tool(
            "recurring_get_recurring_summary",
            start_date="2026-01-01",
            end_date="2026-01-31",
            filters={"needs_review": True},
        )
