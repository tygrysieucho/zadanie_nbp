from datetime import datetime, timedelta, timezone

from db.database import DatabaseManager
from db.models import Flashcard, ReviewRecord
from learning.srs_algorithm import calculate_next_review, INITIAL_EASE_FACTOR


class FlashcardManager:
    """High-level interface for flashcard review using the SM-2 SRS algorithm."""

    def __init__(self, db: DatabaseManager):
        self.db = db

    def get_due_cards(self, limit: int = 20) -> list[Flashcard]:
        """Return up to *limit* flashcards that are due for review right now."""
        return self.db.get_due_cards(limit=limit)

    def record_review(self, card_id: int, rating: int) -> ReviewRecord:
        """
        Record a review for *card_id* with quality *rating* (1-5).

        Fetches the current SM-2 state from the last review record,
        computes the next schedule, and saves a new ReviewRecord.
        """
        if not (1 <= rating <= 5):
            raise ValueError(f"Ocena musi być w zakresie 1-5, otrzymano: {rating}")

        existing = self.db.get_card_review_state(card_id)

        if existing is None:
            # First ever review for this card
            repetitions = 0
            ease_factor = INITIAL_EASE_FACTOR
            interval = 0
        else:
            repetitions = existing.repetitions
            ease_factor = existing.ease_factor
            interval = existing.interval_days

        new_interval, new_ease, new_reps = calculate_next_review(
            repetitions=repetitions,
            ease_factor=ease_factor,
            interval=interval,
            rating=rating,
        )

        now = datetime.now(timezone.utc)
        next_review = now + timedelta(days=new_interval)

        review = ReviewRecord(
            flashcard_id=card_id,
            rating=rating,
            reviewed_at=now.isoformat(),
            next_review_at=next_review.isoformat(),
            interval_days=new_interval,
            ease_factor=new_ease,
            repetitions=new_reps,
        )
        review.id = self.db.save_review(review)
        return review

    def get_stats(self) -> dict:
        """
        Return summary statistics.

        Keys: total_cards, due_today, by_difficulty
        """
        total = self.db.get_flashcard_count()
        due = len(self.db.get_due_cards(limit=10_000))
        by_difficulty = self.db.get_cards_by_difficulty()

        return {
            "total_cards": total,
            "due_today": due,
            "by_difficulty": by_difficulty,
        }
