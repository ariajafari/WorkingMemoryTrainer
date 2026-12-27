# Working Memory Trainer
# Copyright (C) 2026 Aria Jafari
# SPDX-License-Identifier: GPL-3.0-only

import random
from .vocabulary import WORDS

def generate_question(num_words):
    selected_words = random.sample(WORDS, num_words)
    expected_answer = selected_words[::-1]

    return selected_words, expected_answer
