"""
Research agent — Browserless × Agno

Multi-step research workflow using Browserless's stateless tools: search the web
with browserless_search, scrape the most relevant results with browserless_smartscraper,
then summarize. The model picks which tool to call at each step.

All tools used here are stateless single-shot calls — no session affinity required.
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
        exclude_tools=["browserless_agent", "browserless_skill"],
        server_params=StreamableHTTPClientParams(
            url="https://mcp.browserless.io/mcp",
            headers={
                "Authorization": f"Bearer {os.environ['BROWSERLESS_TOKEN']}",
            },
        ),
    ) as mcp_tools:
        agent = Agent(
            model=Claude(id="claude-sonnet-4-6"),
            tools=[mcp_tools],
            instructions=(
                "You are a research assistant. Use browserless_search to find sources, "
                "then browserless_smartscraper to read them. Cite URLs in your output."
            ),
            markdown=True,
        )

        prompt = (
            "Research the current state of WebAssembly outside the browser. "
            "Use browserless_search to find 3 recent authoritative articles, then use "
            "browserless_smartscraper to read the most relevant one and summarize "
            "the key takeaways in 5 bullet points. Cite the URL for each takeaway."
        )

        await agent.aprint_response(prompt, stream=False)


if __name__ == "__main__":
    asyncio.run(main())
