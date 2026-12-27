# Working Memory Trainer
# Copyright (C) 2026 Aria Jafari
# SPDX-License-Identifier: GPL-3.0-only

import os
import time

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame


from .paths import AUDIO_FOLDER


def play_words(words, pause=1.0):
    pygame.mixer.init()

    try:
        for word in words:
            audio_path = AUDIO_FOLDER / f"{word}.mp3"

            # Some ZIP tools encode non-ASCII filenames as #Uxxxx.
            if not audio_path.is_file():
                encoded_word = "".join(
                    char if char.isascii() else f"#U{ord(char):04x}"
                    for char in word
                )
                audio_path = AUDIO_FOLDER / f"{encoded_word}.mp3"

            if not audio_path.is_file():
                raise FileNotFoundError(
                    f"Audio file not found: {audio_path}"
                )

            pygame.mixer.music.load(str(audio_path))
            pygame.mixer.music.play()

            while pygame.mixer.music.get_busy():
                time.sleep(0.1)

            time.sleep(pause)

    finally:
        pygame.mixer.quit()
