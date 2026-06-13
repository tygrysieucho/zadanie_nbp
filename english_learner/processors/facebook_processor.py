import os
import tempfile
from pathlib import Path

import yt_dlp
from faster_whisper import WhisperModel

from config import settings


class FacebookProcessor:
    """Download audio from a Facebook (or any yt-dlp-supported) video URL and transcribe it."""

    def __init__(self):
        self.cookies_file: str = settings.FACEBOOK_COOKIES_FILE
        self.whisper_model_size: str = settings.WHISPER_MODEL
        self._whisper: WhisperModel | None = None

    def _get_whisper(self) -> WhisperModel:
        if self._whisper is None:
            self._whisper = WhisperModel(
                self.whisper_model_size,
                device="cpu",
                compute_type="int8",
            )
        return self._whisper

    def download_and_transcribe(self, url: str) -> str:
        """
        Download audio from *url* with yt-dlp, transcribe with faster-whisper.

        Returns the full transcript as a single string.
        Temporary audio files are removed after transcription.
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            audio_path = self._download_audio(url, tmpdir)
            transcript = self._transcribe(audio_path)
        return transcript

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_ydl_opts(self, output_template: str) -> dict:
        opts: dict = {
            "format": "bestaudio/best",
            "outtmpl": output_template,
            "quiet": True,
            "no_warnings": True,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ],
        }

        cookies = self.cookies_file
        if cookies and Path(cookies).is_file():
            opts["cookiefile"] = cookies

        return opts

    def _download_audio(self, url: str, directory: str) -> str:
        """Download audio to *directory* and return the path of the resulting mp3."""
        output_template = os.path.join(directory, "audio.%(ext)s")
        ydl_opts = self._build_ydl_opts(output_template)

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        # After FFmpegExtractAudio the file is renamed to .mp3
        mp3_path = os.path.join(directory, "audio.mp3")
        if not os.path.isfile(mp3_path):
            # Fallback: find any audio file in the directory
            for fname in os.listdir(directory):
                if fname.startswith("audio"):
                    mp3_path = os.path.join(directory, fname)
                    break

        if not os.path.isfile(mp3_path):
            raise FileNotFoundError(
                f"Nie znaleziono pobranego pliku audio w katalogu: {directory}"
            )
        return mp3_path

    def _transcribe(self, audio_path: str) -> str:
        """Run faster-whisper on *audio_path* and return the full transcript."""
        model = self._get_whisper()
        segments, _info = model.transcribe(audio_path, beam_size=5)
        parts: list[str] = []
        for segment in segments:
            text = segment.text.strip()
            if text:
                parts.append(text)
        return " ".join(parts)
