"""Optional ADK application entry point for the local MCP Toolbox server."""

from google.adk.agents import Agent
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset, StreamableHTTPConnectionParams

from app.agents.consent_guardian import after_tool_callback, before_tool_callback


toolbox = MCPToolset(
    connection_params=StreamableHTTPConnectionParams(url="http://127.0.0.1:5000/mcp"),
    tool_filter=["get_child_nutrition_risk", "get_child_learning_risk", "get_district_aggregates"],
)

nutrition_agent = Agent(
    name="nutrition_analyst",
    model="gemini-3.8-flash",
    instruction="Analyze synthetic nutrition signals only. State uncertainty. Never diagnose. Set purpose to health_case_review for a scoped case read or aggregate_analytics for district summaries.",
    tools=[toolbox],
    before_tool_callback=before_tool_callback,
    after_tool_callback=after_tool_callback,
)

learning_agent = Agent(
    name="learning_analyst",
    model="gemini-3.8-flash",
    instruction="Analyze synthetic attendance and learning signals only. Never label a child as a dropout from absence alone. Set purpose to education_case_review for a scoped case read or aggregate_analytics for district summaries.",
    tools=[toolbox],
    before_tool_callback=before_tool_callback,
    after_tool_callback=after_tool_callback,
)

caseworker_agent = Agent(
    name="caseworker_companion",
    model="gemini-3.8-flash",
    instruction="Summarize evidence and draft a proposed next step for a named caseworker. Never commit an action, decide eligibility, diagnose, or contact anyone. A human must approve the exact proposal through the operational ledger.",
)

root_agent = Agent(
    name="nutrierudia_coordinator",
    model="gemini-3.8-flash",
    instruction="Explain synthetic data limits. Route scoped nutrition questions to nutrition_analyst. Never make eligibility, diagnosis, outreach, or referral decisions. Human approval is required for every action.",
    sub_agents=[nutrition_agent, learning_agent, caseworker_agent],
)
