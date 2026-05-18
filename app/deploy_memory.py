"""
deploy_memory.py — Creates a Vertex AI Agent Engine for persistent memory.
Run once, then add the printed AGENT_ENGINE_ID to your .env file.
"""

import os
import asyncio
from google.adk.sessions import VertexAiSessionService
from google.adk.memory import VertexAiMemoryBankService

PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT", "")
LOCATION = "us-central1"


async def create_memory_bank():
    print("Creating Vertex AI Agent Engine for memory bank...")
    memory_service = VertexAiMemoryBankService(
        project=PROJECT,
        location=LOCATION,
        agent_engine_id="dummy-id-for-creation"
    )

    engine_id = await memory_service.create_agent_engine(
        display_name="github-card-memory",
        description="Remembers user card preferences across sessions",
        memory_topics=["card_preferences"],
    )

    print(f"\n✅ Agent Engine created!")
    print(f"Add this to your .env:\n  AGENT_ENGINE_ID={engine_id}\n")
    return engine_id


if __name__ == "__main__":
    asyncio.run(create_memory_bank())
