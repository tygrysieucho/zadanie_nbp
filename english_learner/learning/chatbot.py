import json
from datetime import datetime, timezone

import anthropic

from config import settings
from db.database import DatabaseManager
from db.models import ConversationSession

_SYSTEM_TEMPLATE = (
    "You are a friendly English conversation partner helping a Polish speaker improve their English. "
    "The current conversation topic is: {topic}.\n\n"
    "Guidelines:\n"
    "- Respond primarily in English.\n"
    "- Gently correct grammar or vocabulary mistakes by rephrasing naturally, "
    "without making the learner feel bad.\n"
    "- Try to use vocabulary and phrases related to the topic '{topic}'.\n"
    "- When you introduce a new or difficult word, add a brief Polish explanation in parentheses, "
    "e.g. 'resilience (odporność)'.\n"
    "- Keep responses concise (2-4 sentences) to encourage back-and-forth dialogue.\n"
    "- Occasionally ask the learner a follow-up question to keep the conversation going."
)


class Chatbot:
    """Interactive English conversation partner powered by Claude."""

    def __init__(self, db: DatabaseManager):
        self.db = db
        self._client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.model = settings.CLAUDE_MODEL

    # ------------------------------------------------------------------
    # Session management
    # ------------------------------------------------------------------

    def start_session(self, topic: str) -> ConversationSession:
        """Create and persist a new conversation session for *topic*."""
        session = ConversationSession(
            topic=topic,
            messages_json=json.dumps([]),
            started_at=datetime.now(timezone.utc).isoformat(),
        )
        session.id = self.db.save_conversation(session)
        return session

    def save_session(self, session: ConversationSession) -> None:
        """Persist the current state of *session* to the database."""
        self.db.save_conversation(session)

    # ------------------------------------------------------------------
    # Conversation
    # ------------------------------------------------------------------

    def chat(self, session: ConversationSession, user_message: str) -> str:
        """
        Send *user_message* in the context of *session*, get Claude's reply.

        Updates *session*.messages_json in-place and persists to DB.
        Returns the assistant's reply text.
        """
        messages: list[dict] = json.loads(session.messages_json)

        # Append the new user turn
        messages.append({"role": "user", "content": user_message})

        system_prompt = _SYSTEM_TEMPLATE.format(topic=session.topic)

        try:
            response = self._client.messages.create(
                model=self.model,
                max_tokens=2000,
                system=system_prompt,
                messages=messages,
            )
            assistant_text = response.content[0].text.strip()
        except anthropic.APIError as exc:
            assistant_text = (
                f"[Błąd połączenia z Claude: {exc}. Spróbuj ponownie.]"
            )

        # Append assistant reply to history
        messages.append({"role": "assistant", "content": assistant_text})

        # Persist updated history
        session.messages_json = json.dumps(messages, ensure_ascii=False)
        self.save_session(session)

        return assistant_text
