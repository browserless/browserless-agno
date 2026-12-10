"""
Browser agent (multi-turn) — Browserless × Agno

Tier 2: multi-turn browserless_agent flow. The agent navigates → snapshots →
clicks → re-snapshots → extracts. Each step is a separate tools/call request,
so they must share the same MCP session and land on the same droplet.

Agno's MCPTools is an async context manager. The single ClientSession opened
inside `async with MCPTools(...)` is reused across all tool invocations, so
multi-turn flows preserve browser state automatically. No workaround needed
(unlike Python langchain-mcp-adapters or llama-index-tools-mcp, which open a
fresh session per tool invocation by default).
"""
import asyncio
import os

from agno.agent import Agent
from agno.models.anthropic import Claude
from agno.tools.mcp import MCPTools, StreamableHTTPClientParams

import logging

# Silence an MCP SDK pydantic validation warning on server progress notifications.
# Harmless and unrelated to tool call results.
logging.getLogger().addFilter(
    lambda r: "Failed to validate notification" not in r.getMessage()
)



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
        await mcp_tools.session.call_tool(
            "browserless_agent",
            arguments={"method": "goto", "params": {"url": "https://example.com"}},
        )
        await mcp_tools.session.call_tool(
            "browserless_agent", arguments={"method": "snapshot"}
        )
        result = await mcp_tools.session.call_tool(
            "browserless_agent",
            arguments={"method": "text", "params": {"selector": "h1"}},
        )
        print("multi-turn proof:", result.content[0].text)
        if "Example Domain" not in result.content[0].text:
            raise SystemExit("Session state was not preserved between calls")

        # --- full agent loop with every Browserless tool ---
        agent = Agent(
            model=Claude(id="claude-sonnet-4-6"),
            tools=[mcp_tools],
            instructions=(
                "You drive a real browser via the browserless_agent tool. "
                "Always snapshot the page before extracting elements so you "
                "know what selectors are available. Use selector references "
                "from the snapshot when calling text/click."
            ),
            markdown=True,
        )

        print("\n--- full agent run ---")
        await agent.aprint_response(
            "Use browserless_agent to navigate to https://news.ycombinator.com, "
            "click the first story link, and report the title and first paragraph "
            "of that page.",
            stream=False,
        )


if __name__ == "__main__":
    asyncio.run(main())
