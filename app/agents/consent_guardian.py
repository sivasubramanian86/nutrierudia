"""Deterministic ADK callbacks that gate and audit every MCP call."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.ledger import ConsentActionLedger, ConsentDenied


TOOL_SCOPES = {
    "get_child_nutrition_risk": "health",
    "get_health_history": "health",
    "get_child_learning_risk": "education",
    "get_school_history": "education",
    "get_scheme_history": "education",
    "validate_scheme_eligibility": "education",
}
AGGREGATE_TOOLS = {"get_district_aggregates", "get_school_risk_summary"}
CATALOG_TOOLS = {"search_entries", "lookup_entry", "lookup_context"}
BLOCKED_TOOLS = {"create_referral", "record_case_action", "approve_action"}
ALLOWED_PURPOSES = {
    "health_case_review", "education_case_review", "eligibility_review",
    "case_coordination", "aggregate_analytics", "semantic_lookup",
}


@lru_cache(maxsize=1)
def _local_ledger() -> ConsentActionLedger:
    path = Path(os.getenv("NUTRIERUDIA_LEDGER_PATH", ".local/action_ledger.sqlite3"))
    path.parent.mkdir(parents=True, exist_ok=True)
    return ConsentActionLedger(path)


def before_tool_callback(tool: Any, args: dict[str, Any], tool_context: Any) -> dict[str, str] | None:
    name = getattr(tool, "name", "")
    agent = getattr(tool_context, "agent_name", "unknown_agent")
    purpose = str(args.get("purpose", ""))
    ledger = _local_ledger()
    allowed_tools = set(TOOL_SCOPES) | AGGREGATE_TOOLS | CATALOG_TOOLS
    if name in BLOCKED_TOOLS or name not in allowed_tools:
        ledger.audit_external_tool(agent=agent, purpose=purpose or "unknown", tool=name,
                                   arguments=args, summary="tool blocked by allowlist",
                                   approval="denied", reason="tool_not_allowlisted_for_agent")
        return {"status": "denied", "reason": "tool is not available to this agent"}
    if purpose not in ALLOWED_PURPOSES:
        ledger.audit_external_tool(agent=agent, purpose=purpose or "unknown", tool=name,
                                   arguments=args, summary="tool blocked before execution",
                                   approval="denied", reason="purpose_missing_or_invalid")
        return {"status": "denied", "reason": "a valid purpose is required"}
    scope = TOOL_SCOPES.get(name)
    if scope:
        child_id = args.get("child_id")
        if not isinstance(child_id, str) or not child_id:
            ledger.audit_external_tool(agent=agent, purpose=purpose, tool=name,
                                       arguments=args, summary="tool blocked before execution",
                                       approval="denied", reason="child_id_required_for_scoped_read")
            return {"status": "denied", "reason": "a child ID is required for this scoped read"}
        try:
            ledger.authorize_read(child_id, scope, agent=agent, purpose=purpose, tool=name)
        except ConsentDenied:
            return {"status": "denied", "reason": "consent scope does not authorize this read"}
    else:
        ledger.audit_external_tool(agent=agent, purpose=purpose, tool=name,
                                   arguments=args, summary="non-child tool call authorized")
    return None


def after_tool_callback(tool: Any, args: dict[str, Any], tool_context: Any,
                        tool_response: Any) -> None:
    name = getattr(tool, "name", "")
    agent = getattr(tool_context, "agent_name", "unknown_agent")
    if isinstance(tool_response, dict):
        summary = "result_keys=" + ",".join(sorted(str(key) for key in tool_response)[:12])
    elif isinstance(tool_response, list):
        summary = f"result_rows={len(tool_response)}"
    else:
        summary = f"result_type={type(tool_response).__name__}"
    _local_ledger().audit_external_tool(
        agent=agent,
        purpose=str(args.get("purpose", "unknown")),
        tool=name,
        arguments=args,
        summary=summary,
    )
    return None
