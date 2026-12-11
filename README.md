# Browserless × Agno

Runnable Python examples for the [Browserless](https://www.browserless.io/?utm_source=github&utm_medium=referral&utm_campaign=browserless-agno&utm_content=intro) MCP server, using Agno's first-party [`MCPTools`](https://docs.agno.com/tools/mcp/overview).

Part of **[Browserless](https://www.browserless.io/?utm_source=github&utm_medium=referral&utm_campaign=browserless-agno&utm_content=top-banner)**: real browsers for AI agents and automation, in our cloud or yours.

[Get a free API key](https://www.browserless.io/signup/email?plan=free&utm_source=github&utm_medium=referral&utm_campaign=browserless-agno&utm_content=cta-api-key) · [Docs](https://docs.browserless.io/mcp/browserless-mcp-server/setup?utm_source=github&utm_medium=referral&utm_campaign=browserless-agno&utm_content=cta-docs) · [Quickstart](#setup)

The hosted endpoint at `https://mcp.browserless.io/mcp` exposes one stateful browser tool, `browserless_agent`, alongside stateless REST and account tools. Agno's `MCPTools` is an async context manager that owns one MCP `ClientSession` for the lifetime of the `async with` block.

`browserless_agent` sessions are **one-shot by default** (MCP server v1.33.0+): the browser closes after each call. For a multi-step flow, set `keepSessionAlive: true` on the **first** call, pass the returned `sessionId` on every later call, and close the browser when you're done. See [session lifetime](https://docs.browserless.io/mcp/browser-agent?utm_source=github&utm_medium=referral&utm_campaign=browserless-agno&utm_content=session-lifetime#session-lifetime).

| | Stateless tools | Stateful tool |
|---|---|---|
| | `smartscraper`, `search`, `map`, `crawl`, `export`, `performance`, `function`, `skill` | `agent` |
| Use case | Single-shot scraping, research, data extraction | Multi-step browser flows that keep one browser across calls (`keepSessionAlive` + `sessionId`) |

The server also exposes read-only account tools (`account`, `usage`, `logs`, `sessions`, `profiles`). The full list is in the [MCP server docs](https://docs.browserless.io/mcp/browserless-mcp-server/setup?utm_source=github&utm_medium=referral&utm_campaign=browserless-agno&utm_content=tools#tools).

## Setup

```bash
uv pip install -r requirements.txt
export BROWSERLESS_TOKEN=<your-token>
export ANTHROPIC_API_KEY=<your-key>
```

Get a Browserless token: [sign up for free](https://www.browserless.io/signup/email?plan=free&utm_source=github&utm_medium=referral&utm_campaign=browserless-agno&utm_content=token).

## Scripts

| Script | What it shows | Tier |
|---|---|---|
| `quickstart.py` | Connect, list tools, call `browserless_smartscraper` directly, run an Agno `Agent` with stateless tools | 1 (stateless) |
| `research_agent.py` | Multi-step search → scrape → summarize using stateless tools | 1 (stateless) |
| `browser_agent.py` | Multi-turn `browserless_agent` with `keepSessionAlive` + `sessionId`: navigate → snapshot → click → re-snapshot → extract | 2 (stateful) |

## Run

```bash
uv run --with-requirements requirements.txt python quickstart.py
uv run --with-requirements requirements.txt python research_agent.py
uv run --with-requirements requirements.txt python browser_agent.py
```

## Quick connect

```python
import asyncio
import os

from agno.tools.mcp import MCPTools, StreamableHTTPClientParams

async def main():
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
        listed = await mcp_tools.session.list_tools()
        print([t.name for t in listed.tools])

asyncio.run(main())
```

## Why no `_run_session()` workaround?

Python's `langchain-mcp-adapters` and `llama-index-tools-mcp` open a fresh MCP `ClientSession` per `tool.invoke()` call by default. Agno's `MCPTools` keeps one session open for the whole `async with` block, so you don't need a wrapper to hold the MCP connection. Browser state is a separate thing: `browserless_agent` keeps a browser between calls only when the first call sets `keepSessionAlive: true` and later calls pass the returned `sessionId`. See sister cookbooks for the Python frameworks that need a session wrapper: [`browserless/browserless-langchain`](https://github.com/browserless/browserless-langchain), [`browserless/browserless-llamaindex`](https://github.com/browserless/browserless-llamaindex). Mastra ([`browserless/mastra-cookbook`](https://github.com/browserless/mastra-cookbook)) is the TypeScript equivalent.

## Links

- Browserless MCP server setup: [docs.browserless.io/mcp/browserless-mcp-server/setup](https://docs.browserless.io/mcp/browserless-mcp-server/setup?utm_source=github&utm_medium=referral&utm_campaign=browserless-agno&utm_content=docs)
- Agno MCP docs: [docs.agno.com/tools/mcp](https://docs.agno.com/tools/mcp/overview)
- Agno: [github.com/agno-agi/agno](https://github.com/agno-agi/agno)

## More from Browserless

- [`browserless`](https://github.com/browserless/browserless): headless browsers for Puppeteer and Playwright, in Docker or our cloud.
- [`browserless-mcp`](https://github.com/browserless/browserless-mcp): give any AI agent a real browser through the Model Context Protocol.
- [`browserless-cli`](https://github.com/browserless/browserless-cli): turn logins from your local browser into reusable cloud profiles, from your terminal.
- [`bap-py`](https://github.com/browserless/bap-py): Python client for the Browser Automation Protocol (BAP).
- Other plugins: [Claude Code](https://github.com/browserless/claude-plugin), [Cursor](https://github.com/browserless/cursor-mcp-plugin), [Gemini CLI](https://github.com/browserless/gemini-extension), [n8n](https://github.com/browserless/n8n-nodes-browserless-api), [Dify](https://github.com/browserless/dify-plugin).
- Other framework examples: [LangChain](https://github.com/browserless/browserless-langchain), [LlamaIndex](https://github.com/browserless/browserless-llamaindex), [Mastra](https://github.com/browserless/mastra-cookbook).
- [All repositories](https://github.com/browserless)

[YouTube](https://www.youtube.com/@browserless) · [Blog](https://www.browserless.io/blog?utm_source=github&utm_medium=referral&utm_campaign=browserless-agno&utm_content=footer) · [Changelog](https://www.browserless.io/changelog?utm_source=github&utm_medium=referral&utm_campaign=browserless-agno&utm_content=footer) · [Status](https://status.browserless.io/) · [X](https://x.com/browserless) · [LinkedIn](https://www.linkedin.com/company/browserless)
