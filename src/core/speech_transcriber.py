# Working Memory Trainer
# Copyright (C) 2026 Aria Jafari
# SPDX-License-Identifier: GPL-3.0-only

import re
from pathlib import Path

from faster_whisper import WhisperModel
from rapidfuzz.distance import Levenshtein

from .vocabulary import WORDS
from .speech_recorder import RECORDINGS_FOLDER
from .paths import MODEL_FOLDER


# Configuration
REQUIRED_MODEL_FILES = (
    "config.json",
    "model.bin",
    "preprocessor_config.json",
    "tokenizer.json",
    "vocabulary.json",
)
DEVICE = "cpu"
COMPUTE_TYPE = "int8"

LANGUAGE = "fa"
BEAM_SIZE = 1

WORD_SET = set(WORDS)

# Lazy model loading
_model = None


def get_model():
    global _model

    if _model is None:
        missing = [
            name for name in REQUIRED_MODEL_FILES
            if not (MODEL_FOLDER / name).is_file()
            or (MODEL_FOLDER / name).stat().st_size == 0
        ]
        if missing:
            raise FileNotFoundError(
                f"Incomplete local speech model: {MODEL_FOLDER}. "
                f"Missing or empty files: {', '.join(missing)}. "
                "Download the complete Nava-ct2 model before running transcription."
            )

        _model = WhisperModel(
            str(MODEL_FOLDER),
            device=DEVICE,
            compute_type=COMPUTE_TYPE,
            local_files_only=True,
        )

    return _model


# Persian text normalization
def normalize_persian(text):

    replacements = {
        "ي": "ی",
        "ى": "ی",
        "ك": "ک",
        "ۀ": "ه",
        "ة": "ه",
        "ؤ": "و",
        "إ": "ا",
        "أ": "ا",
        "ٱ": "ا",
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    text = re.sub(r"[\u064B-\u065F\u0670]", "", text)
    text = text.replace("\u200c", " ")
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    return text


# Correct recognized words using the fixed vocabulary
def correct_word(word):

    if word in WORD_SET:
        return word

    distances = [
        (candidate, Levenshtein.distance(word, candidate))
        for candidate in WORD_SET
    ]

    min_distance = min(distance for _, distance in distances)

    closest_words = [
        candidate
        for candidate, distance in distances
        if distance == min_distance
    ]

    if min_distance == 1 and len(closest_words) == 1:
        return closest_words[0]

    return "نامفهوم"


# Extract and correct target words
def extract_target_words(normalized_text):

    recognized_words = normalized_text.split()

    return [
        correct_word(word)
        for word in recognized_words
    ]


# Audio transcription
def transcribe_audio(audio_path):
    """Transcribe audio and delete recordings created by this app."""

    audio_path = Path(audio_path)
    is_temporary_recording = (
        audio_path.parent.resolve() == RECORDINGS_FOLDER.resolve()
    )

    if not audio_path.exists():
        raise FileNotFoundError(
            f"Audio file not found: {audio_path}"
        )

    if not audio_path.is_file():
        raise ValueError(
            f"Audio path is not a file: {audio_path}"
        )

    try:
        model = get_model()

        segments, info = model.transcribe(
            str(audio_path),
            language=LANGUAGE,
            beam_size=BEAM_SIZE,
            without_timestamps=True,
            condition_on_previous_text=False,
        )

        original_text = " ".join(
            segment.text.strip()
            for segment in segments
        )

        normalized_text = normalize_persian(original_text)

        recognized_words = extract_target_words(
            normalized_text
        )

        return {
            "original_text": original_text,
            "normalized_text": normalized_text,
            "recognized_words": recognized_words,
            "language": info.language,
            "language_probability": info.language_probability,
        }

    finally:
        # Delete only recordings created in the app's temporary directory.
        # Never delete an external audio file supplied for transcription.
        if is_temporary_recording:
            audio_path.unlink(missing_ok=True)
