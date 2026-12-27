import re
from wordfreq import zipf_frequency


class WordFilter:
    """Detects uncommon/hard English words using Zipf frequency scores."""

    def __init__(self, threshold: float = 4.2, min_length: int = 4):
        # Lower threshold = fewer, harder words only (try 3.8 to 4.5)
        self.threshold = threshold
        self.min_length = min_length

    def find_hard_words(self, sentence: str) -> list[str]:
        if not sentence:
            return []

        tokens = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", sentence)
        hard_words = []

        for idx, word in enumerate(tokens):
            if "'" in word or len(word) < self.min_length:
                continue

            # Skip likely proper nouns (capitalized words inside a sentence)
            if idx > 0 and word[0].isupper():
                continue

            lower = word.lower()
            score = zipf_frequency(lower, "en")

            # Score > 0 ignores typos/gibberish not in English word lists
            if 0 < score < self.threshold:
                if lower not in [w.lower() for w in hard_words]:
                    hard_words.append(word)

        return hard_words