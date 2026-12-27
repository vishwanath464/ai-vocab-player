import sqlite3
from datetime import datetime


class VocabCache:
    """SQLite cache and personal vocabulary notebook (vocab.db)."""

    def __init__(self, db_path: str = "vocab.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS words (
                    word TEXT PRIMARY KEY,
                    english_meaning TEXT NOT NULL,
                    hindi_meaning TEXT NOT NULL,
                    context_sentence TEXT,
                    movie_name TEXT,
                    date_added TEXT
                )
            """)

    def get(self, word: str) -> tuple[str, str] | None:
        """Returns (english_meaning, hindi_meaning) if cached, else None."""
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT english_meaning, hindi_meaning FROM words WHERE word = ?",
                (word.lower(),),
            ).fetchone()
            return (row[0], row[1]) if row else None

    def save(
        self,
        word: str,
        english: str,
        hindi: str,
        context_sentence: str = "",
        movie_name: str = "",
    ):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO words
                (word, english_meaning, hindi_meaning, context_sentence, movie_name, date_added)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    word.lower(),
                    english,
                    hindi,
                    context_sentence,
                    movie_name,
                    datetime.now().strftime("%Y-%m-%d %H:%M"),
                ),
            )