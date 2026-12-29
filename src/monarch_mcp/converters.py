from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from monarch_api import TagMatch, recurring_legacy
from monarch_api.types.cashflow import CashflowFilter
from monarch_api.types.categories import CategoryType
from monarch_api.types.receipts import (
    ReceiptFilter,
    ReceiptLineItemUpdate,
    ReceiptSource,
    ReceiptStatus,
)
from monarch_api.types.recurring import RecurringFilter
from monarch_api.types.reports import ReportGroup, ReportSort, ReportTimeframe
from monarch_api.types.transactions import (
    TransactionFilter,
    TransactionReviewStatus,
    TransactionSort,
    TransactionSplitDraft,
    TransactionVisibility,
)
from pydantic import BaseModel

from monarch_mcp.schemas import (
    CashflowFilterInput,
    LegacyRecurringFilterInput,
    ReceiptFilterInput,
    ReceiptLineItemUpdateInput,
    RecurringSummaryFilterInput,
    TransactionFilterInput,
    TransactionSplitDraftInput,
)


def input_dict(data: BaseModel | dict[str, Any]) -> dict[str, Any]:
    if isinstance(data, BaseModel):
        return data.model_dump(exclude_none=True)
    return data


def category_type(value: str | None) -> CategoryType | None:
    return CategoryType(value) if value is not None else None


def cashflow_filter(data: CashflowFilterInput | dict[str, Any] | None) -> CashflowFilter | None:
    if data is None:
        return None
    data = input_dict(data)
    return CashflowFilter(
        account_ids=data.get("account_ids"),
        category_ids=data.get("category_ids"),
        category_group_ids=data.get("category_group_ids"),
        merchant_ids=data.get("merchant_ids"),
        tag_ids=data.get("tag_ids"),
        include_hidden=data.get("include_hidden", False),
    )


def transaction_filter(
    data: TransactionFilterInput | dict[str, Any] | None,
) -> TransactionFilter | None:
    if data is None:
        return None
    values = dict(input_dict(data))
    values["category_type"] = category_type(values.get("category_type"))
    values["tag_match"] = enum_or_none(TagMatch, values.get("tag_match"))
    values["transaction_visibility"] = enum_or_none(
        TransactionVisibility, values.get("transaction_visibility")
    )
    return TransactionFilter(**values)


def recurring_filter(
    data: RecurringSummaryFilterInput | dict[str, Any] | None,
) -> RecurringFilter | None:
    return RecurringFilter(**input_dict(data)) if data is not None else None


def legacy_recurring_filter(
    data: LegacyRecurringFilterInput | dict[str, Any] | None,
) -> recurring_legacy.RecurringFilter | None:
    return recurring_legacy.RecurringFilter(**input_dict(data)) if data is not None else None


def receipt_filter(data: ReceiptFilterInput | dict[str, Any] | None) -> ReceiptFilter | None:
    if data is None:
        return None
    data = input_dict(data)
    status = data.get("status")
    source = data.get("source")
    return ReceiptFilter(
        status=ReceiptStatus(status) if status is not None else None,
        source=ReceiptSource(source) if source is not None else None,
    )


def receipt_line_items(
    values: Sequence[ReceiptLineItemUpdateInput | dict[str, Any]] | None,
) -> list[ReceiptLineItemUpdate] | None:
    if values is None:
        return None
    items = [input_dict(item) for item in values]
    return [
        ReceiptLineItemUpdate(
            line_item_id=str(item["line_item_id"]),
            title=item.get("title"),
            category_id=item.get("category_id"),
            price=item.get("price"),
            quantity=item.get("quantity"),
        )
        for item in items
    ]


def transaction_split_drafts(
    values: Sequence[TransactionSplitDraftInput | dict[str, Any]],
) -> list[TransactionSplitDraft]:
    drafts = [input_dict(item) for item in values]
    return [
        TransactionSplitDraft(
            amount=item["amount"],
            id=item.get("id"),
            date=item.get("date"),
            merchant_name=item.get("merchant_name"),
            category_id=item.get("category_id"),
            notes=item.get("notes"),
            hide_from_reports=item.get("hide_from_reports"),
            review_status=enum_or_none(
                TransactionReviewStatus,
                item.get("review_status"),
            ),
            needs_review=item.get("needs_review"),
            needs_review_by_user_id=item.get("needs_review_by_user_id"),
            owner_user_id=item.get("owner_user_id"),
            tag_ids=item.get("tag_ids"),
            goal_id=item.get("goal_id"),
        )
        for item in drafts
    ]


def report_group(value: str | None) -> ReportGroup | None:
    return ReportGroup(value) if value is not None else None


def report_groups(value: str | Sequence[str] | None) -> ReportGroup | list[ReportGroup] | None:
    if value is None:
        return None
    if isinstance(value, str):
        return ReportGroup(value)
    return [ReportGroup(item) for item in value]


def report_timeframe(value: str | None) -> ReportTimeframe | None:
    return ReportTimeframe(value) if value is not None else None


def report_sort(value: str | None) -> ReportSort | None:
    return ReportSort(value) if value is not None else None


def transaction_sort(value: str | None) -> TransactionSort:
    return TransactionSort(value) if value is not None else TransactionSort.DATE_DESCENDING


def review_status(value: str | None) -> TransactionReviewStatus | None:
    return enum_or_none(TransactionReviewStatus, value)


def enum_or_none(enum_type, value):
    if value is None:
        return None
    return enum_type(value)
