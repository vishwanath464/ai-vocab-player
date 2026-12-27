import os
from dotenv import load_dotenv
from google import genai
from PyQt6.QtCore import QThread, pyqtSignal

from cache_db import VocabCache

load_dotenv()


class MeaningWorker(QThread):
    """Fetches English + Hindi contextual meaning without freezing the video."""

    meaning_ready = pyqtSignal(str, str, str)  # word, english, hindi

    def __init__(
        self,
        word: str,
        sentence: str,
        movie_name: str,
        cache: VocabCache,
        model_name: str = "gemini-3.5-flash-lite",
    ):
        super().__init__()
        self.word = word
        self.sentence = sentence
        self.movie_name = movie_name
        self.cache = cache
        self.model_name = model_name

    def run(self):
        # 1. Check local SQLite cache first (instant & free)
        cached = self.cache.get(self.word)
        if cached:
            english, hindi = cached
            self.meaning_ready.emit(self.word.capitalize(), english, hindi)
            return

        # 2. Otherwise query Gemini
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            print("Missing GEMINI_API_KEY in .env")
            return

        try:
            client = genai.Client(api_key=api_key)
            prompt = (
                f'Movie dialogue: "{self.sentence}"\n'
                f'Give the short contextual meaning of the word "{self.word}" '
                f"in BOTH simple English and Hindi (Devanagari).\n"
                f"Reply strictly in this exact 2-line format with no extra text:\n"
                f"EN: short simple English meaning\n"
                f"HI: छोटा हिंदी अर्थ"
            )
            response = client.models.generate_content(
                model=self.model_name,
                contents=prompt,
            )
            text = (response.text or "").strip()

            english, hindi = "", ""
            for line in text.splitlines():
                if line.upper().startswith("EN:"):
                    english = line.split(":", 1)[1].strip()
                elif line.upper().startswith("HI:"):
                    hindi = line.split(":", 1)[1].strip()

            if english and hindi:
                self.cache.save(
                    self.word, english, hindi, self.sentence, self.movie_name
                )
                self.meaning_ready.emit(self.word.capitalize(), english, hindi)
        except Exception as e:
            print(f"[AI lookup error for '{self.word}']: {e}")
