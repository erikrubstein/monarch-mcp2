from __future__ import annotations

from unittest.mock import Mock

import monarch_api as api
import pytest
from monarch_api import TransactionPage, TransactionSort

from monarch_mcp.groups import reports, transactions


def test_list_transactions_maps_filter_and_sort(monkeypatch, tmp_path) -> None:
    session_path = tmp_path / "session.json"
    session_path.write_text(
        '{"token":"token-123","token_expiration":null,"user_id":"user-123","email":"person@example.com"}',
        encoding="utf-8",
    )

    def fake_list_transactions(
        session,
        *,
        filters=None,
        limit=100,
        offset=0,
        sort=None,
    ):
        assert session.token == "token-123"
        assert filters.account_ids == ["account-1"]
        assert limit == 25
        assert offset == 5
        assert sort is TransactionSort.AMOUNT_DESCENDING
        return TransactionPage(transactions=[], total_count=0, limit=limit, offset=offset)

    monkeypatch.setattr(
        transactions,
        "api_list_transactions",
        fake_list_transactions,
    )

    result = transactions.list_transactions(
        filters={"account_ids": ["account-1"]},
        limit=25,
        offset=5,
        sort="amount",
        session_path=str(session_path),
    )

    assert result["total_count"] == 0
    assert result["limit"] == 25


def test_download_transaction_attachment_serializes_bytes(monkeypatch, tmp_path) -> None:
    session_path = tmp_path / "session.json"
    session_path.write_text(
        '{"token":"token-123","token_expiration":null,"user_id":"user-123","email":"person@example.com"}',
        encoding="utf-8",
    )

    def fake_download_transaction_attachment(session, attachment_id, path=None):
        assert session.token == "token-123"
        assert attachment_id == "attachment-1"
        assert path is None
        return b"hello"

    monkeypatch.setattr(
        transactions,
        "api_download_transaction_attachment",
        fake_download_transaction_attachment,
    )

    result = transactions.download_transaction_attachment(
        "attachment-1",
        session_path=str(session_path),
    )

    assert result["size_bytes"] == 5
    assert result["content_base64"] == "aGVsbG8="


@pytest.mark.anyio
async def test_transaction_and_report_filters_match(call_tool, monkeypatch) -> None:
    filters = {
        "tag_ids": ["t"],
        "tag_match": "not_all",
        "exclude_category_ids": ["c"],
        "exclude_account_ids": ["a", "b"],
        "exclude_merchant_ids": ["m"],
        "exclude_goal_ids": ["goal"],
        "exclude_category_group_ids": ["g"],
        "exclude_owner_user_ids": ["u"],
        "include_jointly_owned": False,
        "imported_from_csv": False,
    }
    row = api.ReportRow(api.ReportGroupValue(date="2026-01-01"), api.ReportSummary())
    for module, name, response, args in (
        (transactions, "list_transactions", TransactionPage([], 0, 10, 0), {}),
        (reports, "get_report_data", api.ReportResult(api.ReportSummary(), [row]), {}),
        (reports, "create_saved_report", api.SavedReport("s", "Saved"), {"name": "Saved"}),
    ):
        query = Mock(return_value=response)
        monkeypatch.setattr(module, f"api_{name}", query)
        result = await call_tool(
            f"{module.__name__.split('.')[-1]}_{name}", filters=filters, **args
        )
        if name == "get_report_data":
            assert result["rows"][0]["group"] == row.group.label
        elif name == "create_saved_report":
            assert result["group_by"] == []
        received = query.call_args.kwargs["filters"]
        assert received.tag_match is api.TagMatch.NOT_ALL
        assert received == api.TransactionFilter(**filters)


@pytest.mark.anyio
async def test_transaction_history_and_paydown_links(call_tool, monkeypatch) -> None:
    history = Mock(
        return_value=[
            api.TransactionChange(
                id="c", timestamp="2026-02-01", event="tags", added_tags=["tag"], raw={"extra": 42}
            )
        ]
    )
    monkeypatch.setattr(transactions, "api_get_transaction_history", history)
    result = await call_tool(
        "transactions_get_transaction_history", transaction_id="t", redirect_posted=False
    )
    assert history.call_args.kwargs["redirect_posted"] is False
    assert result[0]["after"] == ["tag"] and "raw" not in result[0]
    tx = api.Transaction(id="t", date="2026-02-01", amount=100, linked_to_paydown_budget=True)
    change = Mock(return_value=tx)
    monkeypatch.setattr(transactions, "api_create_transaction", change)
    monkeypatch.setattr(transactions, "api_update_transaction", change)
    result = await call_tool(
        "transactions_create_transaction",
        account_id="a",
        date=tx.date,
        merchant_name="Bank",
        category_id="c",
        amount=100,
        linked_to_paydown_budget=True,
    )
    assert result["linked_to_paydown_budget"] is True
    assert change.call_args.kwargs["linked_to_paydown_budget"] is True
    await call_tool(
        "transactions_update_transaction", transaction_id="t", linked_to_paydown_budget=False
    )
    assert change.call_args.kwargs["linked_to_paydown_budget"] is False
    assert change.call_args.kwargs["clear_goal"] is False
