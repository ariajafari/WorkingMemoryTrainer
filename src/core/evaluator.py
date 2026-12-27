# Working Memory Trainer
# Copyright (C) 2026 Aria Jafari
# SPDX-License-Identifier: GPL-3.0-only

def evaluate_response(expected_answer, user_answer):
    positional_score = 0

    for expected, actual in zip(expected_answer, user_answer):
        if expected == actual:
            positional_score += 1

    perfect_round = int(expected_answer == user_answer)

    return positional_score, perfect_round