"""
SM-2 Spaced Repetition algorithm implementation.

Reference: https://www.supermemo.com/en/archives1990-2015/english/ol/sm2
"""

INITIAL_EASE_FACTOR = 2.5
MIN_EASE_FACTOR = 1.3


def calculate_next_review(
    repetitions: int,
    ease_factor: float,
    interval: int,
    rating: int,
) -> tuple[int, float, int]:
    """
    Compute the next review schedule using SM-2.

    Parameters
    ----------
    repetitions : int
        Number of times the card has been successfully recalled in a row
        (reset to 0 on failure).
    ease_factor : float
        Current ease factor (starts at 2.5).
    interval : int
        Current interval in days.
    rating : int
        User quality rating 1-5 where:
        1-2 = complete failure / very hard
        3   = correct with difficulty
        4   = correct with some hesitation
        5   = perfect recall

    Returns
    -------
    (new_interval_days, new_ease_factor, new_repetitions)
    """
    if rating < 3:
        # Failed recall — restart the sequence
        new_interval = 1
        new_repetitions = 0
        new_ease = ease_factor  # ease factor is not penalised on first failure
    else:
        # Successful recall
        if repetitions == 0:
            new_interval = 1
        elif repetitions == 1:
            new_interval = 6
        else:
            new_interval = round(interval * ease_factor)

        # Update ease factor
        new_ease = ease_factor + (0.1 - (5 - rating) * (0.08 + (5 - rating) * 0.02))
        new_ease = max(MIN_EASE_FACTOR, new_ease)
        new_repetitions = repetitions + 1

    return new_interval, new_ease, new_repetitions
