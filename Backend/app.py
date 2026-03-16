from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from chatbot import get_bot_response
from voice_api.voice_chat import router as voice_router

app = FastAPI(title="Chat Backend")

# CORS (React on 3000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include voice router
app.include_router(voice_router)


class ChatRequest(BaseModel):
    message: str = ""


@app.post("/chat")
def chat(req: ChatRequest):
    answer = get_bot_response(req.message)
    return {"answer": answer}
