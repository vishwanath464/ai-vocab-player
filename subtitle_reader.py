import os
import subprocess
import tempfile
import imageio_ffmpeg
import pysrt


class SubtitleReader:
    """Silently loads an .srt file (external or extracted from video) by timestamp."""

    def __init__(self, srt_path: str):
        try:
            self.subs = pysrt.open(srt_path, encoding="utf-8")
        except UnicodeDecodeError:
            self.subs = pysrt.open(srt_path, encoding="iso-8859-1")

    @staticmethod
    def find_matching_srt(video_path: str) -> str | None:
        """Checks if an external .srt with the same name exists next to the movie."""
        base, _ = os.path.splitext(video_path)
        candidate = f"{base}.srt"
        return candidate if os.path.exists(candidate) else None

    @staticmethod
    def extract_embedded_srt(video_path: str) -> str | None:
        """Extracts the first full embedded text subtitle track into a temp .srt."""
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        temp_srt = os.path.join(tempfile.gettempdir(), "ai_vocab_embedded.srt")

        # Check subtitle tracks 0, 1, 2 one at a time and skip tiny watermark tracks
        for idx in range(3):
            if os.path.exists(temp_srt):
                os.remove(temp_srt)

            cmd = [
                ffmpeg_exe,
                "-y",
                "-i", video_path,
                "-map", f"0:s:{idx}",
                temp_srt,
            ]
            result = subprocess.run(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            if (
                result.returncode == 0
                and os.path.exists(temp_srt)
                and os.path.getsize(temp_srt) > 1000
            ):
                return temp_srt

        return None

    def get_text_at(self, seconds: float, lookahead_sec: float = 0.0) -> str:
        """Returns clean spoken text at (seconds + lookahead_sec)."""
        target = max(0.0, seconds + lookahead_sec)
        active = self.subs.at(seconds=target)
        if not active:
            return ""
        lines = [item.text_without_tags.replace("\n", " ") for item in active]
        return " ".join(lines).strip()