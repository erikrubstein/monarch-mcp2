from __future__ import annotations

import inspect
from collections.abc import Callable
from functools import wraps
from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field

from monarch_mcp.output import OutputMode, shape_output
from monarch_mcp.serialization import raw_output

READ_PREFIXES = ("download_", "get_", "list_", "load_", "search_")
WRITE_PREFIXES = (
    "archive_",
    "clear_",
    "confirm_",
    "contribute_",
    "create_",
    "link_",
    "match_",
    "move_",
    "reactivate_",
    "rename_",
    "reorder_",
    "reset_",
    "restore_",
    "save_",
    "set_",
    "skip_",
    "unmatch_",
    "unlink_",
    "unskip_",
    "unsplit_",
    "update_",
    "upload_",
    "withdraw_",
)
DESTRUCTIVE_PREFIXES = ("clear_", "delete_", "remove_", "reset_")
SPECIAL_DESCRIPTIONS = {
    "get_debt_paydown_plan": "Preview a debt payoff schedule without changing accounts or the budget. Extra payments require avalanche or snowball.",
    "save_debt_paydown_plan_to_budget": (
        "Recalculate the plan from current balances and write it to the budget. "
        "Omit account_ids to include all projected accounts. Passing a subset "
        "excludes the other projected accounts from the paydown budget."
    ),
    "set_debt_paydown_budget_amount": "Set a monthly debt payment for one account in the budget.",
    "create_account_group": "Create a custom account group. First use can also initialize starter groups.",
    "delete_account_group": "Delete a custom group without deleting its member accounts.",
    "move_account_to_group": "Move an account to a group, or pass null to ungroup it. Position is zero-based.",
    "update_account": "Edit account settings or payment details. Rates are percentages. Pass an empty string to clear notes.",
    "get_transaction_history": "Get a transaction's change history, following a pending transaction to its posted version by default.",
    "create_transaction": (
        "Create a transaction. Paydown budget linking is independent of savings goals. "
        "If linking fails, check for an existing transaction before retrying."
    ),
    "update_transaction": "Edit a transaction. Use linked_to_paydown_budget independently of savings goal links.",
    "list_recurring_streams": "List independent streams, including detected streams needing review.",
    "list_recurring_occurrences": "List scheduled, paid, overdue, and skipped occurrences. Use scheduled_date for skip actions.",
    "list_recurring_transactions": "List actual linked transactions, not forecasts.",
    "create_recurring_stream": (
        "Create a stream with a signed amount (negative for expenses) and next_date. "
        "Use a preset frequency or a custom cadence_unit and cadence_interval."
    ),
    "update_recurring_stream": "Edit a stream. Use the returned stream ID for subsequent operations.",
    "confirm_recurring_stream": "Confirm a newly detected stream.",
    "skip_recurring_occurrence": "Skip one payment using its original scheduled_date.",
    "unskip_recurring_occurrence": "Undo a skip using the same stream and scheduled_date.",
    "list_receipts": (
        "List uploaded and emailed receipts, optionally filtered by source or status."
    ),
}


def register_api_tool(
    mcp: FastMCP,
    group: str,
    function_name: str,
    function: Callable,
) -> None:
    tool_name = f"{group}_{function_name}"
    wrapped = _with_output_controls(tool_name, function)
    mcp.tool(
        name=tool_name,
        title=_title(group, function_name),
        description=_description(group, function_name),
        annotations=_annotations(function_name),
    )(wrapped)


def _with_output_controls(tool_name: str, function: Callable) -> Callable:
    @wraps(function)
    def wrapped(
        *args: Any,
        output_mode: OutputMode = "summary",
        fields: list[str] | None = None,
        **kwargs: Any,
    ) -> Any:
        with raw_output(output_mode == "raw"):
            result = function(*args, **kwargs)
        return shape_output(tool_name, result, output_mode=output_mode, fields=fields)

    wrapped.__signature__ = _signature_with_output_controls(function)  # type: ignore[attr-defined]
    wrapped.__annotations__ = {
        "output_mode": OutputMode,
        "fields": list[str] | None,
        "return": Any,
    }
    return wrapped


def _signature_with_output_controls(function: Callable) -> inspect.Signature:
    signature = inspect.signature(function, eval_str=True)
    parameters = list(signature.parameters.values())
    parameters.extend(
        [
            inspect.Parameter(
                "output_mode",
                inspect.Parameter.KEYWORD_ONLY,
                default="summary",
                annotation=Annotated[
                    OutputMode,
                    Field(
                        description=(
                            "Output shape to return. Use summary for compact CLI-style "
                            "defaults, full for complete structured data without raw, "
                            "and raw for complete structured data including raw payloads."
                        )
                    ),
                ],
            ),
            inspect.Parameter(
                "fields",
                inspect.Parameter.KEYWORD_ONLY,
                default=None,
                annotation=Annotated[
                    list[str] | None,
                    Field(
                        description=(
                            "Optional dotted output field paths to return, such as "
                            "['id', 'merchant.name', 'category.name']."
                        )
                    ),
                ],
            ),
        ]
    )
    return signature.replace(parameters=parameters, return_annotation=Any)


def _description(group: str, function_name: str) -> str:
    action = function_name.replace("_", " ")
    default = f"{action.capitalize()}."
    if group == "recurring_legacy":
        description = f"Legacy merchant-based Recurring only. {default}"
    else:
        description = SPECIAL_DESCRIPTIONS.get(function_name, default)
        if group == "recurring":
            description = f"Recurring 2.0 only. {description}"
    if function_name.startswith(DESTRUCTIVE_PREFIXES):
        description += " This may delete, clear, reset, or otherwise remove data."
    elif function_name.startswith(WRITE_PREFIXES):
        description += " This may create or update Monarch data."
    return description


def _annotations(function_name: str) -> ToolAnnotations:
    read_only = function_name.startswith(READ_PREFIXES)
    destructive = function_name.startswith(DESTRUCTIVE_PREFIXES)
    return ToolAnnotations(
        title=_title("", function_name).strip(),
        readOnlyHint=read_only,
        destructiveHint=destructive,
        idempotentHint=read_only,
        openWorldHint=True,
    )


def _title(group: str, function_name: str) -> str:
    words = [word.capitalize() for word in f"{group} {function_name}".replace("_", " ").split()]
    return " ".join(word for word in words if word)
