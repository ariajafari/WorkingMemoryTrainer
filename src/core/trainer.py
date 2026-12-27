# Working Memory Trainer
# Copyright (C) 2026 Aria Jafari
# SPDX-License-Identifier: GPL-3.0-only

import os
import sys
import time

from .question_generator import generate_question
from .audio_player import play_words
from .speech_recorder import (
    start_recording, stop_recording, MAX_RECORDING_DURATION,
)
from .speech_transcriber import transcribe_audio
from .evaluator import evaluate_response


# Keep console output in English without changing scoring data.
ENGLISH_WORDS = {
    '\u06a9\u062a\u0627\u0628': 'book',
    '\u0645\u062f\u0627\u062f': 'pencil',
    '\u0642\u06cc\u0686\u06cc': 'scissors',
    '\u067e\u0631\u0686\u0645': 'flag',
    '\u062a\u0644\u0641\u0646': 'telephone',
    '\u0633\u0627\u0639\u062a': 'clock',
    '\u062e\u0648\u0631\u0634\u06cc\u062f': 'sun',
    '\u06a9\u0628\u0648\u062a\u0631': 'pigeon',
    '\u062f\u0633\u062a': 'hand',
    '\u0646\u0627\u0645\u0641\u0647\u0648\u0645': '[unrecognized]',
}


def display_words(words):
    """Return English labels without changing the original answers."""
    return " ".join(ENGLISH_WORDS.get(word, "[unrecognized]") for word in words)


def record_answer():
    """Record audio until Enter is pressed or the timeout is reached."""

    input("Press ENTER to start recording...")

    print("\nInitializing microphone...")

    start_recording(auto_stop=False)

    try:
        print("Recording started.")
        print("Press ENTER to stop recording.")
        print(f"Maximum recording duration: {MAX_RECORDING_DURATION} seconds.")
        start_time = time.monotonic()

        if os.name == "nt":
            import msvcrt

            while time.monotonic() - start_time < MAX_RECORDING_DURATION:
                if msvcrt.kbhit():
                    key = msvcrt.getwch()

                    if key in ("\r", "\n"):
                        break

                time.sleep(0.05)

        else:
            import select

            while time.monotonic() - start_time < MAX_RECORDING_DURATION:
                ready, _, _ = select.select(
                    [sys.stdin], [], [], 0.05
                )

                if ready:
                    sys.stdin.readline()
                    break

        if time.monotonic() - start_time >= MAX_RECORDING_DURATION:
            print("\nMaximum recording duration reached.")

        return stop_recording()

    except BaseException:
        # Stop and discard the temporary WAV if the session is interrupted.
        try:
            stop_recording().unlink(missing_ok=True)
        except Exception:
            pass
        raise


class Trainer:
    def __init__(self, num_words, num_rounds):
        if not isinstance(num_words, int) or not 2 <= num_words <= 9:
            raise ValueError("Number of words must be between 2 and 9.")

        if not isinstance(num_rounds, int) or num_rounds < 1:
            raise ValueError("Number of rounds must be at least 1.")

        self.num_words = num_words
        self.num_rounds = num_rounds
        self.results = []

    def run_round(self, round_number):
        print(f"\nRound {round_number}/{self.num_rounds}")

        # Generate the question and expected answer.
        words, expected_answer = generate_question(self.num_words)

        # Play the words.
        play_words(words)

        # The caller controls the time limit; do not start a second timer.
        recording_path = record_answer()

        # Always discard this temporary recording, even if interrupted.
        try:
            transcription = transcribe_audio(recording_path)
        finally:
            recording_path.unlink(missing_ok=True)
        user_answer = transcription["recognized_words"]

        # Evaluate the response.
        positional_score, perfect_round = evaluate_response(
            expected_answer,
            user_answer
        )

        result = {
            "round": round_number,
            "expected_answer": expected_answer,
            "user_answer": user_answer,
            "positional_score": positional_score,
            "perfect_round": perfect_round,
            "transcription": transcription["original_text"],
        }

        self.results.append(result)
        return result

    def run_session(self):
        for round_number in range(1, self.num_rounds + 1):
            result = self.run_round(round_number)

            print(f"Expected answer: {display_words(result['expected_answer'])}")
            print(f"Your answer: {display_words(result['user_answer'])}")
            print(
                f"Score: {result['positional_score']}/{self.num_words}"
            )

        return self.get_summary()

    def get_summary(self):
        total_points = sum(
            result["positional_score"] for result in self.results
        )
        total_possible = self.num_words * len(self.results)
        perfect_rounds = sum(
            result["perfect_round"] for result in self.results
        )

        return {
            "total_points": total_points,
            "total_possible": total_possible,
            "positional_accuracy": (
                total_points / total_possible if total_possible else 0
            ),
            "perfect_rounds": perfect_rounds,
            "total_rounds": len(self.results),
            "perfect_round_rate": (
                perfect_rounds / len(self.results)
                if self.results else 0
            ),
        }
