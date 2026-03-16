/*
Implement a voice-only chat UI.

Requirements:
- Record user voice using microphone.
- Send recorded audio to backend /voice-chat endpoint.
- Receive audio response and play it automatically.
- No text input or text output.
- Simple start and stop recording buttons.
*/


import React, { useState, useRef } from "react";
import axios from "axios";

const VoiceChat = () => {
	const [isRecording, setIsRecording] = useState(false);
	const [isProcessing, setIsProcessing] = useState(false);
	const [permissionDenied, setPermissionDenied] = useState(false);
	const mediaRecorderRef = useRef(null);
	const mediaStreamRef = useRef(null);
	const chunksRef = useRef([]);
	const audioRef = useRef(null);

	const startRecording = async () => {
		setPermissionDenied(false);
		try {
			const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
			mediaStreamRef.current = stream;
			const options = { mimeType: "audio/webm" };
			const mr = new MediaRecorder(stream, options);
			chunksRef.current = [];
			mr.ondataavailable = (e) => {
				if (e.data && e.data.size > 0) chunksRef.current.push(e.data);
			};
			// When recorder stops, build the final blob and send it
			mr.onstop = async () => {
				const blob = new Blob(chunksRef.current, { type: "audio/webm" });
				try {
					await sendAudioBlob(blob);
				} catch (e) {
					console.error("failed sending audio blob", e);
				}
			};
			mr.start();
			mediaRecorderRef.current = mr;
			setIsRecording(true);
		} catch (err) {
			setPermissionDenied(true);
			console.error("microphone permission denied", err);
		}
	};

	const stopRecording = async () => {
		const mr = mediaRecorderRef.current;
		if (!mr) return;
		mr.stop();
		// Recorder's onstop handler will create the blob and send it.
		setIsRecording(false);

		// Stop tracks
		try {
			mediaStreamRef.current?.getTracks().forEach((t) => t.stop());
		} catch (e) {
			// ignore
		}
	};

	const sendAudioBlob = async (blob) => {
		setIsProcessing(true);
		try {
			const form = new FormData();
			// filename with extension so backend can detect format
			form.append("audio", blob, "recording.webm");

			const res = await axios.post("http://127.0.0.1:8000/voice-chat", form, {
				headers: { "Content-Type": "multipart/form-data" },
				responseType: "arraybuffer",
				timeout: 120000,
			});

			if (res.status !== 200) {
				console.error("voice API returned non-200 status", res.status);
				return;
			}

			const audioBlob = new Blob([res.data], { type: "audio/wav" });
			const url = URL.createObjectURL(audioBlob);
			if (audioRef.current) {
				audioRef.current.src = url;
				// ensure the audio element loads the new source before play
				try {
					audioRef.current.load();
				} catch (e) {
					// ignore if load not supported
				}
				const playPromise = audioRef.current.play();
				if (playPromise && typeof playPromise.then === "function") {
					playPromise.catch((err) => {
						console.warn("autoplay/playback failed", err);
					});
				}
			}
		} catch (err) {
			console.error("voice API error", err);
			// keep UI minimal; no textual transcription shown
		} finally {
			setIsProcessing(false);
		}
	};

	return (
		<div className="flex flex-col items-center gap-3">
			<div className="flex items-center gap-3">
				<button
					onClick={isRecording ? stopRecording : startRecording}
					disabled={isProcessing}
					className={`px-4 py-2 rounded text-white ${isRecording ? "bg-red-500 hover:bg-red-600" : "bg-blue-600 hover:bg-blue-700"} disabled:opacity-50`}
				>
					{isRecording ? "Stop" : "Record"}
				</button>

				<button
					onClick={() => audioRef.current?.play()}
					disabled={isRecording || isProcessing}
					className="px-3 py-2 rounded bg-green-600 text-white hover:bg-green-700 disabled:opacity-50"
				>
					Play
				</button>
			</div>

			<div className="flex items-center gap-2">
				<div className={`w-3 h-3 rounded-full ${isRecording ? "bg-red-500 animate-pulse" : "bg-gray-300"}`}></div>
				<div className="text-sm text-gray-500">
					{permissionDenied ? "Microphone access denied" : isProcessing ? "Processing..." : ""}
				</div>
			</div>

			<audio ref={audioRef} controls className="w-full max-w-md mt-2" />
		</div>
	);
};

export default VoiceChat;



