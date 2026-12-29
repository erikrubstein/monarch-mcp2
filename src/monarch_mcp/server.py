from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from monarch_mcp.groups import (
    accounts,
    auth,
    budget,
    cashflow,
    categories,
    goals,
    household,
    investments,
    merchants,
    receipts,
    recurring,
    recurring_legacy,
    reports,
    tags,
    transactions,
)


def create_mcp() -> FastMCP:
    mcp = FastMCP("monarch")
    auth.register(mcp)
    accounts.register(mcp)
    tags.register(mcp)
    categories.register(mcp)
    cashflow.register(mcp)
    merchants.register(mcp)
    household.register(mcp)
    recurring.register(mcp)
    recurring_legacy.register(mcp)
    investments.register(mcp)
    reports.register(mcp)
    goals.register(mcp)
    budget.register(mcp)
    transactions.register(mcp)
    receipts.register(mcp)
    return mcp


mcp = create_mcp()


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
