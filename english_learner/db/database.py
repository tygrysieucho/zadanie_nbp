import sqlite3
from datetime import datetime, timezone
from typing import Optional

from config.settings import DB_PATH
from db.models import Source, Flashcard, ReviewRecord, ConversationSession


class DatabaseManager:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        """Create all tables if they do not exist."""
        ddl = """
        CREATE TABLE IF NOT EXISTS sources (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            type        TEXT    NOT NULL,
            title       TEXT    NOT NULL,
            url_or_path TEXT    NOT NULL,
            content_text TEXT   NOT NULL,
            processed_at TEXT   NOT NULL
        );

        CREATE TABLE IF NOT EXISTS flashcards (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id        INTEGER NOT NULL REFERENCES sources(id),
            front            TEXT    NOT NULL,
            back             TEXT    NOT NULL,
            context_sentence TEXT    NOT NULL DEFAULT '',
            difficulty       TEXT    NOT NULL DEFAULT 'medium',
            card_type        TEXT    NOT NULL DEFAULT 'vocabulary'
        );

        CREATE TABLE IF NOT EXISTS review_records (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            flashcard_id   INTEGER NOT NULL REFERENCES flashcards(id),
            reviewed_at    TEXT    NOT NULL,
            rating         INTEGER NOT NULL,
            next_review_at TEXT    NOT NULL,
            interval_days  INTEGER NOT NULL,
            ease_factor    REAL    NOT NULL,
            repetitions    INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS conversation_sessions (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            topic         TEXT NOT NULL,
            started_at    TEXT NOT NULL,
            messages_json TEXT NOT NULL DEFAULT '[]'
        );
        """
        with self._get_connection() as conn:
            conn.executescript(ddl)

    # ------------------------------------------------------------------
    # Sources
    # ------------------------------------------------------------------

    def save_source(self, source: Source) -> int:
        sql = """
            INSERT INTO sources (type, title, url_or_path, content_text, processed_at)
            VALUES (?, ?, ?, ?, ?)
        """
        with self._get_connection() as conn:
            cursor = conn.execute(
                sql,
                (source.type, source.title, source.url_or_path,
                 source.content_text, source.processed_at),
            )
            return cursor.lastrowid  # type: ignore[return-value]

    # ------------------------------------------------------------------
    # Flashcards
    # ------------------------------------------------------------------

    def save_flashcard(self, card: Flashcard) -> int:
        sql = """
            INSERT INTO flashcards (source_id, front, back, context_sentence, difficulty, card_type)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        with self._get_connection() as conn:
            cursor = conn.execute(
                sql,
                (card.source_id, card.front, card.back,
                 card.context_sentence, card.difficulty, card.card_type),
            )
            return cursor.lastrowid  # type: ignore[return-value]

    # ------------------------------------------------------------------
    # Reviews
    # ------------------------------------------------------------------

    def save_review(self, review: ReviewRecord) -> int:
        sql = """
            INSERT INTO review_records
                (flashcard_id, reviewed_at, rating, next_review_at, interval_days, ease_factor, repetitions)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        with self._get_connection() as conn:
            cursor = conn.execute(
                sql,
                (review.flashcard_id, review.reviewed_at, review.rating,
                 review.next_review_at, review.interval_days,
                 review.ease_factor, review.repetitions),
            )
            return cursor.lastrowid  # type: ignore[return-value]

    def get_due_cards(self, limit: int = 20) -> list[Flashcard]:
        """Return cards whose next_review_at is <= now (or never reviewed)."""
        now = datetime.now(timezone.utc).isoformat()
        sql = """
            SELECT f.*
            FROM flashcards f
            LEFT JOIN (
                SELECT flashcard_id, MAX(reviewed_at) AS last_reviewed, next_review_at
                FROM review_records
                GROUP BY flashcard_id
            ) r ON f.id = r.flashcard_id
            WHERE r.flashcard_id IS NULL
               OR r.next_review_at <= ?
            LIMIT ?
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql, (now, limit)).fetchall()
        return [
            Flashcard(
                id=row["id"],
                source_id=row["source_id"],
                front=row["front"],
                back=row["back"],
                context_sentence=row["context_sentence"],
                difficulty=row["difficulty"],
                card_type=row["card_type"],
            )
            for row in rows
        ]

    def get_card_review_state(self, card_id: int) -> Optional[ReviewRecord]:
        """Return the most recent ReviewRecord for a flashcard, or None."""
        sql = """
            SELECT * FROM review_records
            WHERE flashcard_id = ?
            ORDER BY reviewed_at DESC
            LIMIT 1
        """
        with self._get_connection() as conn:
            row = conn.execute(sql, (card_id,)).fetchone()
        if row is None:
            return None
        return ReviewRecord(
            id=row["id"],
            flashcard_id=row["flashcard_id"],
            reviewed_at=row["reviewed_at"],
            rating=row["rating"],
            next_review_at=row["next_review_at"],
            interval_days=row["interval_days"],
            ease_factor=row["ease_factor"],
            repetitions=row["repetitions"],
        )

    # ------------------------------------------------------------------
    # Topics / misc
    # ------------------------------------------------------------------

    def get_all_topics(self) -> list[str]:
        """Return distinct source titles that have flashcards."""
        sql = """
            SELECT DISTINCT s.title
            FROM sources s
            INNER JOIN flashcards f ON f.source_id = s.id
            ORDER BY s.title
        """
        with self._get_connection() as conn:
            rows = conn.execute(sql).fetchall()
        return [row["title"] for row in rows]

    def get_flashcard_count(self) -> int:
        with self._get_connection() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM flashcards").fetchone()
        return row["cnt"]

    def get_cards_by_difficulty(self) -> dict[str, int]:
        sql = "SELECT difficulty, COUNT(*) AS cnt FROM flashcards GROUP BY difficulty"
        with self._get_connection() as conn:
            rows = conn.execute(sql).fetchall()
        return {row["difficulty"]: row["cnt"] for row in rows}

    # ------------------------------------------------------------------
    # Conversations
    # ------------------------------------------------------------------

    def save_conversation(self, session: ConversationSession) -> int:
        if session.id is None:
            sql = """
                INSERT INTO conversation_sessions (topic, started_at, messages_json)
                VALUES (?, ?, ?)
            """
            with self._get_connection() as conn:
                cursor = conn.execute(
                    sql, (session.topic, session.started_at, session.messages_json)
                )
                return cursor.lastrowid  # type: ignore[return-value]
        else:
            sql = """
                UPDATE conversation_sessions SET messages_json = ? WHERE id = ?
            """
            with self._get_connection() as conn:
                conn.execute(sql, (session.messages_json, session.id))
            return session.id

    def get_conversation(self, session_id: int) -> Optional[ConversationSession]:
        sql = "SELECT * FROM conversation_sessions WHERE id = ?"
        with self._get_connection() as conn:
            row = conn.execute(sql, (session_id,)).fetchone()
        if row is None:
            return None
        return ConversationSession(
            id=row["id"],
            topic=row["topic"],
            started_at=row["started_at"],
            messages_json=row["messages_json"],
        )
