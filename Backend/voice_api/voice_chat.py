from pathlib import Path
from fastapi import APIRouter, File, UploadFile, HTTPException
from fastapi.responses import Response

router = APIRouter()


@router.get("/health")
def health():
    return {"status": "ok"}


@router.post("/voice-chat")
async def voice_chat(audio: UploadFile = File(...)):
    try:
        audio_bytes = await audio.read()
    except Exception:
        raise HTTPException(status_code=400, detail="could not read uploaded file")

    ext = Path(audio.filename or "").suffix.lower() or ".wav"

    try:
        from chatbot import get_bot_response
        from stt.speech_to_text import transcribe_audio_bytes
        from tts.text_to_speech import text_to_speech_bytes

        transcript = transcribe_audio_bytes(audio_bytes, ext=ext)
        bot_answer = get_bot_response(transcript)
        out_audio = text_to_speech_bytes(bot_answer, ext=".wav")

        return Response(content=out_audio, media_type="audio/wav")

    except Exception:
        # Log full traceback server-side for debugging, but do not expose details to client
        try:
            import traceback

            print("[voice_chat] Internal error:")
            traceback.print_exc()
        except Exception:
            print("[voice_chat] Internal error (traceback unavailable)")
        raise HTTPException(status_code=500, detail="internal server error")
