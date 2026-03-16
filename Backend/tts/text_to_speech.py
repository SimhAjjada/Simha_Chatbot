"""
This module converts LLM-generated text responses
into spoken audio and returns audio data to the caller.
No text should be exposed outside this module.
"""
"""
Implement text-to-speech functionality.

Requirements:
- Accept text input from LLM.
- Convert text into spoken audio.
- Return audio as bytes or file path.
- Do NOT expose text outside this module.
"""

from pathlib import Path
import tempfile
import subprocess
import os
from typing import Optional

__all__ = ["text_to_speech_bytes", "text_to_speech_file"]


def _ffmpeg_convert(in_path: str, out_path: str) -> None:
	try:
		subprocess.run(
			["ffmpeg", "-y", "-i", in_path, out_path],
			check=True,
			stdout=subprocess.DEVNULL,
			stderr=subprocess.DEVNULL,
		)
	except Exception as e:
		raise RuntimeError("ffmpeg conversion failed or ffmpeg not installed") from e


def text_to_speech_bytes(text: str, ext: Optional[str] = ".wav") -> bytes:
	"""Synthesize `text` to audio bytes.

	- Returns raw audio bytes in the requested container/format (default WAV).
	- Primary engine: `pyttsx3` (offline). Fallback: `gTTS` + ffmpeg conversion.
	- Raises RuntimeError if no TTS engine is available.
	"""
	if not isinstance(text, str):
		raise TypeError("text must be a string")

	# Try pyttsx3 (offline) first
	try:
		import pyttsx3

		with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
			tmp_wav = f.name

		engine = pyttsx3.init()
		engine.save_to_file(text, tmp_wav)
		engine.runAndWait()
		try:
			with open(tmp_wav, "rb") as rf:
				data = rf.read()
		finally:
			try:
				os.remove(tmp_wav)
			except Exception:
				pass
		return data
	except Exception:
		pass

	# Fallback: gTTS (requires internet) -> convert to wav using ffmpeg
	try:
		from gtts import gTTS

		tmp_mp3 = None
		tmp_wav = None
		try:
			with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
				tmp_mp3 = f.name

			tts = gTTS(text)
			tts.save(tmp_mp3)

			# convert to wav if requested
			if ext == ".wav":
				with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
					tmp_wav = f.name
				_ffmpeg_convert(tmp_mp3, tmp_wav)
				with open(tmp_wav, "rb") as rf:
					data = rf.read()
			else:
				# return mp3 bytes
				with open(tmp_mp3, "rb") as rf:
					data = rf.read()
			return data
		finally:
			for p in (tmp_mp3, tmp_wav):
				if p and os.path.exists(p):
					try:
						os.remove(p)
					except Exception:
						pass
	except Exception:
		pass

	raise RuntimeError("No available TTS engine (install 'pyttsx3' or 'gTTS' and 'ffmpeg')")


def text_to_speech_file(text: str, out_path: str) -> None:
	"""Synthesize `text` and write audio to `out_path`.

	`out_path` is created/overwritten. The function will choose an available
	backend to produce audio; it does not expose the text elsewhere.
	"""
	data = text_to_speech_bytes(text, ext=Path(out_path).suffix.lower())
	Path(out_path).write_bytes(data)



