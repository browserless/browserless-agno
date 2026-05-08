"""
Quickstart — Browserless × Agno

Connect to the Browserless MCP server, list its tools, call browserless_smartscraper
directly, then run an Agno Agent that uses the stateless tools to scrape Hacker News.

Run:
    export BROWSERLESS_TOKEN=<your-token>
    export ANTHROPIC_API_KEY=<your-key>
    uv run --with-requirements requirements.txt python quickstart.py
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
        # Stateless tools only — exclude the multi-turn browserless_agent + skill helper.
        exclude_tools=["browserless_agent", "browserless_skill"],
        server_params=StreamableHTTPClientParams(
            url="https://mcp.browserless.io/mcp",
            headers={
                "Authorization": f"Bearer {os.environ['BROWSERLESS_TOKEN']}",
            },
        ),
    ) as mcp_tools:
        # Print tool inventory.
        listed = await mcp_tools.session.list_tools()
        print(f"Loaded {len(listed.tools)} tools (full inventory before filter):")
        for t in listed.tools:
            print(f"  - {t.name}")

        # Direct call: smartscraper a deterministic URL.
        scraped = await mcp_tools.session.call_tool(
            "browserless_smartscraper",
            arguments={"url": "https://example.com", "formats": ["markdown"]},
        )
        print("\n--- direct smartscraper call ---")
        print(scraped.content[0].text[:400])

        # Stateless Agent: hand the filtered tools to an Anthropic-backed agent.
        agent = Agent(
            model=Claude(id="claude-sonnet-4-6"),
            tools=[mcp_tools],
            instructions=(
                "You are a research assistant. Use the Browserless tools to scrape "
                "and summarize the web."
            ),
            markdown=True,
        )

        print("\n--- ReAct agent: top 5 HN headlines ---")
        await agent.aprint_response(
            "Scrape https://news.ycombinator.com and list the top 5 headlines as a "
            "markdown bullet list.",
            stream=False,
        )


if __name__ == "__main__":
    asyncio.run(main())
