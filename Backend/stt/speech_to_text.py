"""
This module receives raw audio files from the user
and converts speech into text for internal LLM processing.
The transcribed text must NOT be returned to the frontend.
"""
"""
Implement speech-to-text functionality.

Requirements:
- Accept an audio file input (wav or webm).
- Convert speech to text internally.
- Return only the transcribed text to the caller.
- Do NOT print, log, or expose text to frontend.
- Keep implementation simple.
"""

from pathlib import Path
import tempfile
import subprocess
import os
from typing import Optional

import os
os.environ["PATH"] += os.pathsep + r"C:\ffmpeg\bin"


__all__ = ["transcribe_audio_file", "transcribe_audio_bytes"]


def _convert_to_wav(input_path: Path) -> Path:
	"""Convert input audio to WAV using ffmpeg; returns Path to WAV file.

	Raises RuntimeError when conversion fails.
	"""
	output = input_path.with_suffix(".wav")
	try:
		# Resolve ffmpeg executable: prefer explicit env var, then system PATH
		import shutil

		ffmpeg_exe = os.environ.get("FFMPEG_BINARY") or os.environ.get("FFMPEG_PATH") or shutil.which("ffmpeg") or shutil.which("ffmpeg.exe")
		if not ffmpeg_exe:
			raise RuntimeError(
				"ffmpeg executable not found. Set environment variable FFMPEG_BINARY to the full path or add ffmpeg to PATH."
			)

		# capture stderr so we can see ffmpeg failure details in logs
		completed = subprocess.run(
			[ffmpeg_exe, "-y", "-i", str(input_path), str(output)],
			check=False,
			stdout=subprocess.PIPE,
			stderr=subprocess.PIPE,
			text=True,
		)
		if completed.returncode == 0:
			return output
		# Try again with explicit input format hint when ffmpeg misdetects
		err = completed.stderr.strip()[:2000]
		if input_path.suffix:
			input_fmt = input_path.suffix.lstrip(".")
			completed2 = subprocess.run(
				[ffmpeg_exe, "-y", "-f", input_fmt, "-i", str(input_path), str(output)],
				check=False,
				stdout=subprocess.PIPE,
				stderr=subprocess.PIPE,
				text=True,
			)
			if completed2.returncode == 0:
				return output
			# update error message with second attempt
			err += "; retry with -f gave: " + completed2.stderr.strip()[:2000]
		raise RuntimeError(f"ffmpeg failed (rc={completed.returncode}): {err}")
	except Exception as e:
		raise RuntimeError("ffmpeg conversion failed or ffmpeg not installed: " + str(e)) from e


def transcribe_audio_file(file_path: str) -> str:
	"""Transcribe an audio file and return the transcribed text.

	Supports common audio types; will convert to WAV if necessary.

	- Tries to use `whisper` (if installed) first.
	- Falls back to `SpeechRecognition` library using Google Web Speech API.

	Raises FileNotFoundError when `file_path` doesn't exist, and RuntimeError
	when no STT engine is available or transcription fails.
	"""
	path = Path(file_path)
	if not path.exists():
		raise FileNotFoundError(file_path)

	working_file = path
	if path.suffix.lower() in {".webm", ".m4a", ".mp4", ".ogg", ".flac"}:
		working_file = _convert_to_wav(path)

	# Primary: whisper (if available)
	try:
		import whisper

		model = whisper.load_model("tiny")
		result = model.transcribe(str(working_file))
		return (result.get("text") or "").strip()
	except Exception:
		pass

	# Fallback: SpeechRecognition with Google Web Speech
	try:
		import speech_recognition as sr

		r = sr.Recognizer()
		with sr.AudioFile(str(working_file)) as src:
			audio = r.record(src)
		text = r.recognize_google(audio)
		return text.strip()
	except Exception:
		pass

	raise RuntimeError("No available STT engine (install 'whisper' or 'SpeechRecognition')")


def transcribe_audio_bytes(audio_bytes: bytes, ext: Optional[str] = ".wav") -> str:
	"""Write bytes to a temporary file and transcribe using `transcribe_audio_file`.

	`ext` should include the leading dot (e.g. '.wav' or '.webm').
	Temporary files are removed before returning.
	"""
	tmp = None
	def _detect_ext(b: bytes) -> str:
		if not b:
			return ext or ".wav"
		head = b[:16]
		if head.startswith(b"RIFF"):
			return ".wav"
		if head.startswith(b"\x1A\x45\xDF\xA3"):
			return ".webm"
		if head.startswith(b"OggS"):
			return ".ogg"
		if head.startswith(b"fLaC"):
			return ".flac"
		if head.startswith(b"ID3") or (len(head) >= 2 and head[0] == 0xFF and (head[1] & 0xE0) == 0xE0):
			return ".mp3"
		if b"ftyp" in head:
			return ".mp4"
		return ext or ".wav"

	try:
		detected = _detect_ext(audio_bytes)
		if not detected.startswith("."):
			detected = "." + detected
		# Try converting bytes directly via ffmpeg stdin to avoid container mis-detection
		import shutil

		ffmpeg_exe = os.environ.get("FFMPEG_BINARY") or os.environ.get("FFMPEG_PATH") or shutil.which("ffmpeg") or shutil.which("ffmpeg.exe")
		if ffmpeg_exe:
			out_wav = None
			try:
				with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as outf:
					out_wav = outf.name
				# try without format hint first
				p = subprocess.run(
					[ffmpeg_exe, "-y", "-i", "pipe:0", out_wav],
					input=audio_bytes,
					stdout=subprocess.PIPE,
					stderr=subprocess.PIPE,
				)
				if p.returncode == 0:
					return transcribe_audio_file(out_wav)
				# retry with detected format hint
				fmt = detected.lstrip(".")
				p2 = subprocess.run(
					[ffmpeg_exe, "-y", "-f", fmt, "-i", "pipe:0", out_wav],
					input=audio_bytes,
					stdout=subprocess.PIPE,
					stderr=subprocess.PIPE,
				)
				if p2.returncode == 0:
					return transcribe_audio_file(out_wav)
			finally:
				if out_wav and os.path.exists(out_wav):
					try:
						os.remove(out_wav)
					except Exception:
						pass

		# Fallback: write to temp file with detected suffix and transcribe
		with tempfile.NamedTemporaryFile(suffix=detected, delete=False) as f:
			f.write(audio_bytes)
			tmp = f.name
		return transcribe_audio_file(tmp)
	finally:
		if tmp and os.path.exists(tmp):
			try:
				os.remove(tmp)
			except Exception:
				pass


