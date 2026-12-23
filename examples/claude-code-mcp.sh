#!/usr/bin/env sh
# Three keyless market-data MCP servers for Claude Code. Commands are taken from each project's README.
claude mcp add dexpaprika -- npx -y dexpaprika-mcp@latest
claude mcp add web3-research-mcp -- npx -y web3-research-mcp@latest
claude mcp add tradingmcp -- uvx --from git+https://github.com/atilaahmettaner/tradingmcp tradingmcp
claude mcp list
