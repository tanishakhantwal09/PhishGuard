import os
import shutil
import tempfile
import whisper
from typing import Optional

class AudioWhisperService:
    def __init__(self, model_name: str = "base"):
        self.model_name = model_name
        self.model = None
        try:
            print(f"⏳ Loading Whisper model ({model_name})...")
            self.model = whisper.load_model(model_name)
            print("✅ Whisper model loaded.")
        except Exception as e:
            print(f"⚠️ Warning: Whisper model could not be loaded at startup ({e}). It will retry on first audio scan request.")

    def transcribe_audio(self, audio_bytes: Optional[bytes] = None, file_path: Optional[str] = None) -> str:
        # Whisper runs the external ffmpeg program to decode audio, so check for it first
        if shutil.which("ffmpeg") is None:
            raise RuntimeError("ffmpeg is not installed on the server")

        if self.model is None:
            try:
                print(f"⏳ Attempting on-demand load of Whisper model ({self.model_name})...")
                self.model = whisper.load_model(self.model_name)
                print("✅ Whisper model ready.")
            except Exception as e:
                raise RuntimeError(f"Whisper transcription unavailable: {e}")

        # Save temporary file if raw bytes are passed
        temp_file_path = None
        try:
            if audio_bytes:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_file:
                    temp_file.write(audio_bytes)
                    temp_file_path = temp_file.name
                target_path = temp_file_path
            else:
                target_path = file_path

            result = self.model.transcribe(target_path)
            return result.get("text", "").strip()
        
        finally:
            if temp_file_path and os.path.exists(temp_file_path):
                os.remove(temp_file_path)