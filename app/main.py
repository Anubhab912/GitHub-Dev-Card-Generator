import os
import uuid
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from google.adk.runners import Runner
from google.adk.sessions import VertexAiSessionService
from google.adk.memory import VertexAiMemoryBankService
from google.genai import types as genai_types

from agent import github_card_agent

app = FastAPI(title="GitHub Dev Card Generator")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = Path(__file__).parent / "static" / "cards"
STATIC_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(Path(__file__).parent / "static")), name="static")

session_service = VertexAiSessionService(
    project=os.getenv("GOOGLE_CLOUD_PROJECT", "trial-495115"),
    location="us-central1",
    agent_engine_id=os.getenv("AGENT_ENGINE_ID", "dummy-engine-id")
)
memory_service = VertexAiMemoryBankService(
    project=os.getenv("GOOGLE_CLOUD_PROJECT", "trial-495115"),
    location="us-central1",
    agent_engine_id=os.getenv("AGENT_ENGINE_ID", "dummy-engine-id")
)
runner = Runner(
    agent=github_card_agent,
    app_name="github-card-generator",
    session_service=session_service,
    memory_service=memory_service,
)

APP_NAME = "github-card-generator"
USER_ID = "default-user"


class GenerateRequest(BaseModel):
    username: str


@app.get("/")
async def serve_index():
    index_path = Path(__file__).parent / "static" / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Frontend not found.")
    return FileResponse(str(index_path), media_type="text/html")


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/generate")
async def generate(req: GenerateRequest):
    username = req.username.strip()
    if not username:
        raise HTTPException(status_code=400, detail="Username is required.")

    session_id = f"session-{username}"
    try:
        await session_service.get_session(
            app_name=APP_NAME, user_id=USER_ID, session_id=session_id
        )
    except Exception:
        await session_service.create_session(
            app_name=APP_NAME, user_id=USER_ID, session_id=session_id
        )

    message = genai_types.Content(
        role="user",
        parts=[genai_types.Part(text=f"Generate a dev card for {username}")]
    )

    final_text = ""
    card_url = f"/card/{username}"

    async for event in runner.run_async(
        user_id=USER_ID,
        session_id=session_id,
        new_message=message,
    ):
        if event.is_final_response() and event.content:
            for part in event.content.parts:
                if hasattr(part, "text") and part.text:
                    final_text += part.text

    card_path = STATIC_DIR / f"{username}.html"
    card_exists = card_path.exists()

    return JSONResponse({
        "username": username,
        "message": final_text,
        "card_url": card_url if card_exists else None,
        "card_exists": card_exists,
    })


@app.get("/card/{username}")
async def serve_card(username: str):
    card_path = STATIC_DIR / f"{username}.html"
    if not card_path.exists():
        raise HTTPException(status_code=404, detail=f"No card found for '{username}'. Generate one first.")
    return FileResponse(str(card_path), media_type="text/html")
