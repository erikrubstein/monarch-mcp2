from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP
from monarch_api import (
    confirm_recurring_stream as api_confirm_recurring_stream,
    create_recurring_stream as api_create_recurring_stream,
    get_recurring_stream as api_get_recurring_stream,
    get_recurring_summary as api_get_recurring_summary,
    list_recurring_occurrences as api_list_recurring_occurrences,
    list_recurring_streams as api_list_recurring_streams,
    list_recurring_transactions as api_list_recurring_transactions,
    remove_recurring_stream as api_remove_recurring_stream,
    skip_recurring_occurrence as api_skip_recurring_occurrence,
    unskip_recurring_occurrence as api_unskip_recurring_occurrence,
    update_recurring_stream as api_update_recurring_stream,
)

from monarch_mcp.converters import recurring_filter
from monarch_mcp.schemas import (
    CadenceUnitValue,
    RecurringFilterInput,
    RecurringFrequencyValue,
    RecurringSummaryFilterInput,
)
from monarch_mcp.serialization import to_jsonable
from monarch_mcp.session import require_session
from monarch_mcp.tool_metadata import register_api_tool


def list_recurring_streams(
    *,
    filters: RecurringFilterInput | None = None,
    include_inactive: bool = False,
    include_transfers: bool = True,
    session_path: str | None = None,
) -> Any:
    return to_jsonable(
        api_list_recurring_streams(
            require_session(session_path),
            filters=recurring_filter(filters),
            include_inactive=include_inactive,
            include_transfers=include_transfers,
        )
    )


def get_recurring_stream(recurring_id: str, *, session_path: str | None = None) -> Any:
    return to_jsonable(api_get_recurring_stream(require_session(session_path), recurring_id))


def list_recurring_transactions(recurring_id: str, *, session_path: str | None = None) -> Any:
    return to_jsonable(api_list_recurring_transactions(require_session(session_path), recurring_id))


def list_recurring_occurrences(
    start_date: str,
    end_date: str,
    *,
    filters: RecurringFilterInput | None = None,
    include_inactive: bool = False,
    include_transfers: bool = True,
    session_path: str | None = None,
) -> Any:
    return to_jsonable(
        api_list_recurring_occurrences(
            require_session(session_path),
            start_date,
            end_date,
            filters=recurring_filter(filters),
            include_inactive=include_inactive,
            include_transfers=include_transfers,
        )
    )


def get_recurring_summary(
    start_date: str,
    end_date: str,
    *,
    filters: RecurringSummaryFilterInput | None = None,
    include_inactive: bool = False,
    include_transfers: bool = True,
    session_path: str | None = None,
) -> Any:
    return to_jsonable(
        api_get_recurring_summary(
            require_session(session_path),
            start_date,
            end_date,
            filters=recurring_filter(filters),
            include_inactive=include_inactive,
            include_transfers=include_transfers,
        )
    )


def create_recurring_stream(
    merchant_id: str,
    *,
    amount: float,
    next_date: str,
    frequency: RecurringFrequencyValue | None = None,
    cadence_unit: CadenceUnitValue | None = None,
    cadence_interval: int | None = None,
    name: str | None = None,
    transaction_ids: list[str] | None = None,
    is_active: bool = True,
    session_path: str | None = None,
) -> Any:
    return to_jsonable(
        api_create_recurring_stream(
            require_session(session_path),
            merchant_id,
            transaction_ids=transaction_ids,
            frequency=frequency,
            amount=amount,
            next_date=next_date,
            name=name,
            cadence_unit=cadence_unit,
            cadence_interval=cadence_interval,
            is_active=is_active,
        )
    )


def update_recurring_stream(
    recurring_id: str,
    *,
    frequency: RecurringFrequencyValue | None = None,
    amount: float | None = None,
    next_date: str | None = None,
    name: str | None = None,
    cadence_unit: CadenceUnitValue | None = None,
    cadence_interval: int | None = None,
    is_active: bool | None = None,
    session_path: str | None = None,
) -> Any:
    return to_jsonable(
        api_update_recurring_stream(
            require_session(session_path),
            recurring_id,
            frequency=frequency,
            amount=amount,
            next_date=next_date,
            name=name,
            cadence_unit=cadence_unit,
            cadence_interval=cadence_interval,
            is_active=is_active,
        )
    )


def remove_recurring_stream(
    recurring_id: str,
    *,
    session_path: str | None = None,
) -> Any:
    return to_jsonable(api_remove_recurring_stream(require_session(session_path), recurring_id))


def confirm_recurring_stream(recurring_id: str, *, session_path: str | None = None) -> bool:
    return api_confirm_recurring_stream(require_session(session_path), recurring_id)


def skip_recurring_occurrence(
    recurring_id: str, scheduled_date: str, *, session_path: str | None = None
) -> bool:
    return api_skip_recurring_occurrence(
        require_session(session_path), recurring_id, scheduled_date
    )


def unskip_recurring_occurrence(
    recurring_id: str, scheduled_date: str, *, session_path: str | None = None
) -> bool:
    return api_unskip_recurring_occurrence(
        require_session(session_path), recurring_id, scheduled_date
    )


def register(mcp: FastMCP) -> None:
    register_api_tool(mcp, "recurring", "list_recurring_transactions", list_recurring_transactions)
    register_api_tool(mcp, "recurring", "confirm_recurring_stream", confirm_recurring_stream)
    register_api_tool(mcp, "recurring", "skip_recurring_occurrence", skip_recurring_occurrence)
    register_api_tool(mcp, "recurring", "unskip_recurring_occurrence", unskip_recurring_occurrence)
    register_api_tool(
        mcp,
        "recurring",
        "list_recurring_streams",
        list_recurring_streams,
    )
    register_api_tool(
        mcp,
        "recurring",
        "get_recurring_stream",
        get_recurring_stream,
    )
    register_api_tool(
        mcp,
        "recurring",
        "list_recurring_occurrences",
        list_recurring_occurrences,
    )
    register_api_tool(
        mcp,
        "recurring",
        "get_recurring_summary",
        get_recurring_summary,
    )
    register_api_tool(
        mcp,
        "recurring",
        "create_recurring_stream",
        create_recurring_stream,
    )
    register_api_tool(
        mcp,
        "recurring",
        "update_recurring_stream",
        update_recurring_stream,
    )
    register_api_tool(
        mcp,
        "recurring",
        "remove_recurring_stream",
        remove_recurring_stream,
    )
