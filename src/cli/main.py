# Working Memory Trainer
# Copyright (C) 2026 Aria Jafari
# SPDX-License-Identifier: GPL-3.0-only

import os
import sys
import time
from pathlib import Path

from src.core.audio_player import play_words
from src.core.question_generator import generate_question
from src.core.speech_recorder import (
    start_recording,
    stop_recording,
    MAX_RECORDING_DURATION,
)
from src.core.speech_transcriber import transcribe_audio
from src.core.evaluator import evaluate_response
from src.core.report_generator import generate_session_pdf


# English display labels only. The original Persian words are retained
# for scoring and PDF generation. Unicode escapes keep this file ASCII-only.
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


def console_text(value):
    """Escape non-ASCII characters in user-supplied text and error details."""
    return str(value).encode("ascii", errors="backslashreplace").decode("ascii")


def get_integer(prompt, minimum, maximum):
    """Get an integer within the specified range."""
    while True:
        try:
            value = int(input(prompt))
            if minimum <= value <= maximum:
                return value
            print(f"Please enter a number between {minimum} and {maximum}.")
        except ValueError:
            print("Please enter a valid integer.")


def record_answer():
    """Record audio until Enter is pressed or the timeout is reached."""

    input("Press ENTER to start recording...")

    print("\nInitializing microphone...")

    start_recording(auto_stop=False)

    print("Recording started.")
    print("Press ENTER to stop recording.")
    print(f"Maximum recording duration: {MAX_RECORDING_DURATION} seconds.")

    start_time = time.monotonic()

    try:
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

    except BaseException:
        # Stop and discard the temporary WAV if the session is interrupted.
        try:
            stop_recording().unlink(missing_ok=True)
        except Exception:
            pass
        raise

    print("\nStopping recording...")
    audio_path = stop_recording()

    return audio_path


def display_round_result(result):
    """Display the result of one round."""

    print("\n" + "-" * 40)
    print(f"Round {result['round']} Results")
    print("-" * 40)

    print("Correct answer: ", display_words(result["expected_answer"]))
    print("Your answer:    ", display_words(result["user_answer"]))

    print(
        f"Positional score: "
        f"{result['positional_score']}/{len(result['expected_answer'])}"
    )

    print(
        "Perfect round: "
        + ("Yes" if result["perfect_round"] else "No")
    )

    # Raw Persian transcription is retained in the PDF, not displayed here.


def run_session():
    print("=" * 45)
    print("          WORKING MEMORY TRAINER")
    print("=" * 45)

    participant_name = input("\nParticipant name: ").strip()

    if not participant_name:
        participant_name = "Unknown"

    num_words = get_integer(
        "Number of words per round (2-9): ",
        2,
        9,
    )

    num_rounds = get_integer(
        "Number of rounds (1-20): ",
        1,
        20,
    )

    results = []

    total_points = 0
    total_possible = 0
    perfect_rounds = 0

    for round_number in range(1, num_rounds + 1):

        print("\n" + "=" * 45)
        print(f"ROUND {round_number}/{num_rounds}")
        print("=" * 45)

        # Generate the question
        selected_words, expected_answer = generate_question(num_words)

        print("\nListen carefully to the words.")

        # Play the words
        play_words(selected_words)

        print("\nTry to remember the words in reverse order.")

        # Record the participant's answer
        try:
            audio_path = record_answer()

            # Transcribe the audio
            print("\nTranscribing audio...")

            transcription = transcribe_audio(audio_path)

            user_answer = transcription["recognized_words"]

            print("\nRecognized answer:")
            print(display_words(user_answer))

            # Evaluate the answer
            positional_score, perfect_round = evaluate_response(
                expected_answer,
                user_answer,
            )

        except Exception as error:
            print(f"\nError during this round: {console_text(error)}")

            user_answer = []
            positional_score = 0
            perfect_round = False
            transcription = {"original_text": ""}

        # Store round results
        result = {
            "round": round_number,
            "expected_answer": expected_answer.copy(),
            "user_answer": user_answer,
            "positional_score": positional_score,
            "perfect_round": perfect_round,
            "transcription": transcription["original_text"],
        }

        results.append(result)

        # Update session scores
        total_points += positional_score
        total_possible += num_words

        if perfect_round:
            perfect_rounds += 1

        # Display round result
        display_round_result(result)

        if round_number < num_rounds:
            input("\nPress ENTER to continue to the next round...")

    # Calculate session summary
    positional_accuracy = (
        total_points / total_possible if total_possible else 0
    )

    perfect_round_rate = (
        perfect_rounds / num_rounds if num_rounds else 0
    )

    summary = {
        "total_points": total_points,
        "total_possible": total_possible,
        "positional_accuracy": positional_accuracy,
        "perfect_rounds": perfect_rounds,
        "total_rounds": num_rounds,
        "perfect_round_rate": perfect_round_rate,
    }

    # Display session summary
    print("\n" + "=" * 45)
    print("             SESSION SUMMARY")
    print("=" * 45)

    print(f"Participant: {console_text(participant_name)}")

    print(
        f"Positional accuracy: "
        f"{total_points}/{total_possible}"
    )

    print(
        f"Perfect rounds: "
        f"{perfect_rounds}/{num_rounds}"
    )

    # Ask where to save the report; Enter skips saving.
    while True:
        destination = input(
            "\nEnter PDF file path (or press ENTER to skip): "
        ).strip().strip('"').strip()
        if not destination:
            break

        try:
            output_path = Path(destination).expanduser().resolve()
            if output_path.is_dir():
                output_path = output_path / "WorkingMemoryReport.pdf"
            if output_path.suffix.lower() != ".pdf":
                output_path = output_path.with_name(output_path.name + ".pdf")
            if output_path.exists():
                if input("File exists. Overwrite? [y/N]: ").strip().lower() != "y":
                    continue

            pdf_path = generate_session_pdf(
                participant_name=participant_name,
                num_words=num_words,
                results=results,
                summary=summary,
                output_path=output_path,
            )
            print(f"\nPDF report generated: {console_text(pdf_path)}")
            break
        except Exception as error:
            print(f"\nCould not generate PDF report: {console_text(error)}")

    print("\nSession completed.")


def main():
    try:
        run_session()

    except KeyboardInterrupt:
        print("\n\nSession interrupted by user.")

    except Exception as error:
        print(f"\nAn unexpected error occurred: {console_text(error)}")


if __name__ == "__main__":
    main()