from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class Source:
    type: str  # 'email_pdf' | 'facebook_video'
    title: str
    url_or_path: str
    content_text: str
    processed_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    id: Optional[int] = None


@dataclass
class Flashcard:
    source_id: int
    front: str
    back: str
    context_sentence: str
    difficulty: str  # 'easy' | 'medium' | 'hard'
    card_type: str   # 'vocabulary' | 'phrase' | 'idiom'
    id: Optional[int] = None


@dataclass
class ReviewRecord:
    flashcard_id: int
    rating: int  # 1-5
    next_review_at: str
    interval_days: int
    ease_factor: float
    repetitions: int
    reviewed_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    id: Optional[int] = None


@dataclass
class ConversationSession:
    topic: str
    messages_json: str  # JSON-encoded list of {"role": ..., "content": ...}
    started_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    id: Optional[int] = None
