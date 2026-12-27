# AI Hard-Word Meaning Video Player

A standalone Windows desktop video player built with Python and PyQt6 that helps you learn English vocabulary naturally while watching local movies—without cluttering the screen with subtitles.

It reads subtitles silently in the background, automatically detects difficult words using Zipf word-frequency scoring, and displays context-aware **English + Hindi (Devanagari)** meanings in a floating top-right card.

## Features
- **Hands-Free Hard-Word Detection:** Uses `wordfreq` Zipf frequency scoring to filter out common words and isolate genuinely challenging vocabulary.
- **Context-Aware AI Meanings:** Powered by the Gemini API (`gemini-3.5-flash-lite`) to explain each word based on the exact movie dialogue.
- **Zero Subtitle Clutter:** Reads external `.srt` files or automatically extracts embedded English subtitle tracks from `.mkv` files via FFmpeg—without drawing subtitles on screen.
- **Floating Top-Right Overlay:** Semi-transparent meaning card stays pinned over the video in both windowed and fullscreen modes.
- **Dual-Audio Support:** Automatically detects and switches to the English audio track on dual-audio movies.
- **Local SQLite Caching:** Saves looked-up words in `vocab.db` so repeated words load instantly with zero extra API calls.


 ##Screenshots

 
<img width="1920" height="1080" alt="Screenshot (1534)" src="https://github.com/user-attachments/assets/c4766e7f-746e-4a92-90c1-8a60c2f24928" />
<img width="1920" height="1080" alt="Screenshot (1537)" src="https://github.com/user-attachments/assets/aff2f054-cc22-4f77-b5a1-ccf4d1da1dc8" />
<img width="1920" height="1080" alt="Screenshot (1539)" src="https://github.com/user-attachments/assets/0e1e8da3-30b8-472d-be67-cd099f4d4c36" />
<img width="1920" height="1080" alt="Screenshot (1541)" src="https://github.com/user-attachments/assets/79c3377f-e379-4a0f-a4d8-a7df772ce05d" />





## Tech Stack
- **UI & Media Engine:** Python 3.12, PyQt6 (`QMediaPlayer`, `QVideoWidget`, `QThread`)
- **NLP & AI:** `wordfreq`, `google-genai` (`gemini-3.5-flash-lite`)
- **Subtitles & Storage:** `pysrt`, `imageio-ffmpeg`, SQLite3, `python-dotenv`

## Setup & Installation

1. **Clone the repository**
   ```powershell
   git clone [https://github.com/vishwanath464/ai-vocab-player.git](https://github.com/vishwanath464/ai-vocab-player.git)
   cd ai-vocab-player
   ```

2. **Create and activate a virtual environment**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. **Install dependencies**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Add your Gemini API key**
   Create a `.env` file in the project root:
   ```env
   GEMINI_API_KEY=your_api_key_here
   ```

5. **Run the player**
   ```powershell
   python main.py
   ```

## Keyboard Shortcuts
| Key | Action |
| :--- | :--- |
| `Space` | Play / Pause |
| `F` / Double-Click | Toggle Fullscreen |
| `Esc` | Exit Fullscreen |
| `Left` / `Right` | Seek -5s / +5s |
