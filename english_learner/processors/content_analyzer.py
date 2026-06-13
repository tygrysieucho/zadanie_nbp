import json
import logging

import anthropic

from config import settings

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = (
    "You are an English language teacher. "
    "Extract educational content for Polish speakers learning English. "
    "Always respond with ONLY a valid JSON array — no markdown, no prose, no code fences."
)

_USER_TEMPLATE = """
Analyze the following English text and extract up to 20 educational flashcards for Polish learners.

Source title: {title}

Text:
\"\"\"
{text}
\"\"\"

Return ONLY a JSON array where each element is an object with these exact keys:
- "front": the English word, phrase, or idiom (string)
- "back": the Polish translation or explanation (string)
- "context_sentence": a short example sentence from or inspired by the text (string)
- "card_type": one of "vocabulary", "phrase", or "idiom" (string)
- "difficulty": one of "easy", "medium", or "hard" (string)

Example element:
{{"front": "resilience", "back": "odporność, sprężystość", "context_sentence": "Her resilience helped her overcome every obstacle.", "card_type": "vocabulary", "difficulty": "medium"}}

Important:
- Do NOT wrap the array in any object.
- Do NOT include any text outside the JSON array.
- Include a mix of vocabulary, phrases and idioms where present in the text.
- Difficulty should reflect how common the word/phrase is for a Polish English learner.
"""


class ContentAnalyzer:
    """Use Claude to extract vocabulary flashcards from arbitrary English text."""

    def __init__(self):
        self._client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.model = settings.CLAUDE_MODEL

    def analyze(self, text: str, source_title: str) -> list[dict]:
        """
        Send *text* to Claude and parse the returned JSON flashcard list.

        Returns a list of dicts with keys: front, back, context_sentence,
        card_type, difficulty.  Returns an empty list on any error.
        """
        # Trim text to avoid excessive token usage
        trimmed = text[:8000] if len(text) > 8000 else text

        user_message = _USER_TEMPLATE.format(
            title=source_title,
            text=trimmed,
        )

        try:
            response = self._client.messages.create(
                model=self.model,
                max_tokens=2000,
                system=_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_message}],
            )
        except anthropic.APIError as exc:
            logger.warning("Błąd API Claude podczas analizy treści: %s", exc)
            return []

        raw = response.content[0].text.strip()

        # Strip accidental markdown code fences if present
        if raw.startswith("```"):
            lines = raw.splitlines()
            # Remove first and last fence lines
            inner = [
                line for line in lines
                if not line.strip().startswith("```")
            ]
            raw = "\n".join(inner).strip()

        try:
            data = json.loads(raw)
            if not isinstance(data, list):
                logger.warning(
                    "Claude zwrócił obiekt zamiast tablicy JSON. Pomijam."
                )
                return []
            validated: list[dict] = []
            required_keys = {"front", "back", "context_sentence", "card_type", "difficulty"}
            for item in data:
                if isinstance(item, dict) and required_keys.issubset(item.keys()):
                    validated.append({k: item[k] for k in required_keys})
            return validated
        except json.JSONDecodeError as exc:
            logger.warning(
                "Nie udało się sparsować JSON od Claude: %s\nOdpowiedź: %.200s",
                exc,
                raw,
            )
            return []
