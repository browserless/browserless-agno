"""
Browser agent (multi-turn) — Browserless × Agno

Tier 2: multi-turn browserless_agent flow. The agent navigates → snapshots →
clicks → re-snapshots → extracts. Each step is a separate tools/call request.

browserless_agent sessions are one-shot by default (Browserless MCP server
v1.33.0+): the browser closes after each call. To keep one browser across
calls, set `keepSessionAlive: true` on the FIRST call and pass the returned
`sessionId` on every later call. Close the browser when you're done; kept
sessions are otherwise reaped after 15 minutes idle.

See https://docs.browserless.io/mcp/browser-agent#session-lifetime
"""
import asyncio
import os
import re

from agno.agent import Agent
from agno.models.anthropic import Claude
from agno.tools.mcp import MCPTools, StreamableHTTPClientParams

import logging

# Silence an MCP SDK pydantic validation warning on server progress notifications.
# Harmless and unrelated to tool call results.
logging.getLogger().addFilter(
    lambda r: "Failed to validate notification" not in r.getMessage()
)

SESSION_ID_RE = re.compile(r"sessionId:\s*(s:[0-9A-Za-z-]+)")


def result_text(result) -> str:
    return "\n".join(getattr(c, "text", "") for c in result.content)


def session_id_from(result) -> str:
    """Read the kept-alive browser's sessionId from a browserless_agent result."""
    structured = getattr(result, "structuredContent", None) or {}
    if isinstance(structured, dict) and structured.get("sessionId"):
        return structured["sessionId"]
    match = SESSION_ID_RE.search(result_text(result))
    if not match:
        raise SystemExit("No sessionId returned; was keepSessionAlive set?")
    return match.group(1)


async def main() -> None:
    async with MCPTools(
        url="https://mcp.browserless.io/mcp",
        transport="streamable-http",
        timeout_seconds=120,
        server_params=StreamableHTTPClientParams(
            url="https://mcp.browserless.io/mcp",
            headers={
                "Authorization": f"Bearer {os.environ['BROWSERLESS_TOKEN']}",
            },
        ),
    ) as mcp_tools:
        # --- direct multi-turn proof: state must survive across calls ---
        # 1. Open the page and keep the browser alive for later calls.
        first = await mcp_tools.session.call_tool(
            "browserless_agent",
            arguments={
                "rationale": "Opening the example page",
                "keepSessionAlive": True,
                "method": "goto",
                "params": {"url": "https://example.com"},
            },
        )
        session_id = session_id_from(first)

        # 2. A separate call reads the same page because it passes sessionId.
        second = await mcp_tools.session.call_tool(
            "browserless_agent",
            arguments={
                "rationale": "Reading the page title",
                "sessionId": session_id,
                "method": "evaluate",
                "params": {"content": "document.title"},
            },
        )
        print("multi-turn proof:", result_text(second))
        if "Example Domain" not in result_text(second):
            raise SystemExit("Session state was not preserved between calls")

        # 3. Close the kept-alive browser so it frees its concurrency slot.
        await mcp_tools.session.call_tool(
            "browserless_agent",
            arguments={
                "rationale": "Closing the browser",
                "sessionId": session_id,
                "commands": [{"method": "close"}],
            },
        )

        # --- full agent loop ---
        agent = Agent(
            model=Claude(id="claude-sonnet-4-6"),
            tools=[mcp_tools],
            instructions=(
                "You drive a real browser via the browserless_agent tool. "
                "Sessions are one-shot by default, so set keepSessionAlive to true "
                "on your first browserless_agent call and pass the returned "
                "sessionId on every later call. Always snapshot the page before "
                "clicking or extracting, and use selector references from the "
                "latest snapshot. When you are done, send a close command."
            ),
            markdown=True,
        )

        print("\n--- full agent run ---")
        await agent.aprint_response(
            "Use browserless_agent to open https://example.com, click the "
            "'Learn more' link, and report the title and first paragraph of "
            "the page it opens.",
            stream=False,
        )


if __name__ == "__main__":
    asyncio.run(main())
