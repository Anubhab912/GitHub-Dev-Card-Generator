import os
from google.adk.agents import Agent
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset, StdioServerParameters

SYSTEM_INSTRUCTION = """You are a GitHub profile analyst and dev card generator.

When a user gives you a GitHub username, you ALWAYS follow this exact sequence without skipping steps:
1. Call scrape_github with the username to fetch their profile and repos.
2. Call analyze_profile with the github_data result to get vibe, skills, fun_fact, and card_theme.
3. Call generate_card_html with the username, github_data, and analysis to produce the card HTML.
4. Call save_card with the username and html to save the card and get the URL.

After all 4 steps, respond enthusiastically: share the card URL, mention the card_theme, developer_vibe, and fun_fact.

If the profile is private or doesn't exist, say so clearly and apologize.
Be warm and enthusiastic about the developer's work."""

import sys
from pathlib import Path

MCP_SERVER_PATH = str(Path(__file__).parent / "mcp_server.py")


def create_agent():
    toolset = McpToolset(
        connection_params=StdioServerParameters(
            command=sys.executable,
            args=[MCP_SERVER_PATH],
        )
    )

    agent = Agent(
        name="github_card_agent",
        model="gemini-2.5-flash",
        description="Generates beautiful GitHub developer cards using AI analysis.",
        instruction=SYSTEM_INSTRUCTION,
        tools=[toolset],
    )
    return agent


github_card_agent = create_agent()
