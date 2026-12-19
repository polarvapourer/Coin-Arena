# @Author: Ibrahim Bashir
# @Date: 19 December 2026
# @Version: 1.0.0
# Coin flips and the bootstrap. No screen code lives here, so it is easy to test.

import random


def assign_models(num_questions, model_a, model_b, rng):
    # Flip a fair coin for every question. Returns a list like ['llama3.1:8b', 'qwen3.5:4b', ...].
    assignment = []
    for _ in range(num_questions):
        # rng.random() gives a number from 0 to 1; below 0.5 means "heads" -> model A.
        if rng.random() < 0.5:
            assignment.append(model_a)
        else:
            assignment.append(model_b)
    return assignment


def accuracy(marks):
    # Share of correct answers. marks is a list of 1 (right) and 0 (wrong).
    return sum(marks) / len(marks)


def bootstrap_gap(marks_a, marks_b, repeats=10000, rng=None):
    """Estimate how wide the uncertainty around (accuracy A minus accuracy B) is.

    Idea: pretend your results are the whole world. Redraw each group with
    replacement (same group sizes), measure the gap, repeat many times, then
    read off the middle 95% of those gaps.

    Returns (gap, low, high). Raises ValueError if either group is empty.
    """
    if not marks_a or not marks_b:
        raise ValueError("Both models need at least one marked answer.")
    if rng is None:
        rng = random.Random()

    gap = accuracy(marks_a) - accuracy(marks_b)

    gaps = []
    for _ in range(repeats):
        # random.choices draws with replacement.
        fake_a = rng.choices(marks_a, k=len(marks_a))
        fake_b = rng.choices(marks_b, k=len(marks_b))
        gaps.append(accuracy(fake_a) - accuracy(fake_b))

    gaps.sort()
    low = gaps[int(0.025 * repeats)]
    high = gaps[int(0.975 * repeats) - 1]
    return gap, low, high
