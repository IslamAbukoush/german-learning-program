# Deutsch

Double-click **Open Deutsch.cmd** to open the local desktop app on Windows. Study works offline with Python 3.9 or newer and Edge or Chrome. The launcher uses the system browser if neither standalone window is available. Fonts, study data, and pronunciations are bundled.

Open a deck, choose a direction or noun mode, then choose **All cards**, a range such as **21–40**, or **Last selection**. Ranges are inclusive and use stable frequency order within the selected deck. Opening **Nouns** lets you pick **Top 207 frequently used nouns** or any of 11 beginner topic collections (**Family & people**, **Fruits**, **Vegetables**, **Food & drinks**, **Body**, **Home & furniture**, **Clothing**, **Animals**, **Nature & weather**, **Travel & city**, **Time & calendar**); every noun collection supports **German → English**, **English → German**, **Gender** (excluding plural-only nouns), and **Plural** (for nouns that have one). Concrete nouns and verbs reveal an offline visual photograph alongside the answer, while abstract words stay cleanly text-only. In **Verbs**, revealing a card opens an inline covered conjugation grid directly on the card: choose any tense, mood, or infinitive/participle group, click covered tiles to reveal each form, click revealed forms to hear them in **Original**, **Eva**, or **Bernd**, or use **Reveal all / Hide all**. In **Pronouns**, all seven German pronoun families (**Personal**, **Reflexive**, **Possessive**, **Demonstrative**, **Relative**, **Interrogative**, **Indefinite**) are organized into covered study tables with plain-English role labels: click any cell to reveal it, click a revealed word to hear it in **Original**, **Eva**, or **Bernd**, click a row or column header to toggle it, or press **Space** / **Random cell** to drill random covered cells. After revealing a flashcard answer, choose **Got it** to count the card as recalled or **Practice again** to send it to the end of this round. Missed cards can return as often as needed. The round finishes when you mark every selected card as recalled. Space reveals or selects **Got it**. Escape returns to setup.

Use the three side-by-side voice buttons on every vocabulary card, verb conjugation grid, and pronoun table to play **Original**, **Eva**, or **Bernd** offline. Deck selections are saved in the local browser profile.

## Course

The collection contains 800 eligible entries ranked by frequency in the IDS FOLK spoken-language corpus, plus complete reference tables for all seven German pronoun families. Very common transcript stems are normalized to learner-facing words. Proper names and transcript markers are excluded. A headword with multiple uses gets one core English cue. Articles, noun plurals, and verb inflections come from the bundled course data. Every headword, noun plural, pronoun, verb conjugation, alternate spelling, infinitive with zu, and participle has offline audio in all three voices.

The **Sources & recordings** link in the library opens attribution information, including the creator and file page for every human recording. Dictionary recordings may pronounce the bare noun. Synthetic noun recordings include the article. Each complete verb answer is voiced as one phrase.

The [design guide](DESIGN.md) and [reference screens](design/references/) define the visual system. The shared theme is in `app/theme.css`.

## Local commands

- `python deutsch.py --pilot` opens the original 20-word pilot.
- `python deutsch.py --serve-only` runs the same app in a regular browser. The terminal prints the loopback URL.
- `python scripts/check_ui.py` checks the running local app with Playwright and Edge.
- `python scripts/check_course.py --decode` checks the final course, all primary audio references, and every audio payload. The decode pass uses NumPy and SoundFile.
- `python scripts/check_pronunciation.py --model PATH` checks a 32-card sample of each alternate voice against independent German speech recognition. Use a local multilingual faster-whisper base model with SciPy, SoundFile, and NumPy.

## Rebuilding the content

The installed app needs only the Python standard library. Rebuilding the course is optional. Use a separate environment with `requests`, `beautifulsoup4`, `piper-tts`, `lameenc`, and `onnxruntime`. The preparation cache can live outside the project.

1. Run `python scripts/build_vocab.py --cache CACHE`. It downloads the FOLK lemma frequency table and the German Kaikki dictionary, joins the curated cues in `scripts/cues.txt`, and writes the offline course.
2. Run `python scripts/build_audio.py --cache CACHE --human` to import available Commons recordings with per-file credits.
3. Download the German [Thorsten high model and configuration](https://huggingface.co/rhasspy/piper-voices/tree/main/de/de_DE/thorsten/high) into CACHE as `voice.onnx` and `voice.onnx.json`. Run `python scripts/build_audio.py --cache CACHE` to fill missing clips. Committed clips survive interruption. A CUDA-equipped build environment with compatible PyTorch, ONNX Runtime GPU, and ONNX can add `--gpu --batch-size 16`.
4. For the two alternate voices, install PyTorch in the build environment and save the [Silero German v3 model](https://models.silero.ai/models/tts/de/v3_de.pt) as `CACHE/v3_de.pt`. Run the audio builder once with `--voice Eva` and once with `--voice Bernd`. It verifies the model checksum and renders each vocabulary item individually at 24 kHz.
5. Run the course and UI checks. Study uses the recordings in `app/data/audio.sqlite`; the models and online sources are needed only to rebuild them.

The bundled data preserves the selected rankings and dictionary forms. A fresh import from later source releases can change them.
