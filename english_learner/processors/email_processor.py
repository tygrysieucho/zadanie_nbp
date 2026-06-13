import email
import imaplib
from email.message import Message
from typing import Optional

from config import settings


class EmailProcessor:
    """Connect to an IMAP mailbox and fetch PDF attachments from unread emails."""

    def __init__(self):
        self.host: str = settings.EMAIL_HOST
        self.port: int = settings.EMAIL_PORT
        self.user: str = settings.EMAIL_USER
        self.password: str = settings.EMAIL_PASSWORD
        self._conn: Optional[imaplib.IMAP4_SSL] = None

    def connect(self) -> None:
        """Open an IMAP SSL connection and select INBOX."""
        self._conn = imaplib.IMAP4_SSL(self.host, self.port)
        self._conn.login(self.user, self.password)
        self._conn.select("INBOX")

    def disconnect(self) -> None:
        """Close the IMAP connection gracefully."""
        if self._conn is not None:
            try:
                self._conn.close()
                self._conn.logout()
            except Exception:
                pass
            finally:
                self._conn = None

    def fetch_new_pdfs(self) -> list[tuple[str, bytes]]:
        """
        Search for unread emails that contain PDF attachments.

        Returns a list of (filename, pdf_bytes) tuples.
        Each processed email is marked as read (Seen).
        """
        if self._conn is None:
            raise RuntimeError("Nie połączono z serwerem IMAP. Wywołaj najpierw connect().")

        results: list[tuple[str, bytes]] = []

        # Search for UNSEEN messages
        status, data = self._conn.search(None, "UNSEEN")
        if status != "OK" or not data or not data[0]:
            return results

        message_ids: list[bytes] = data[0].split()

        for msg_id in message_ids:
            status, msg_data = self._conn.fetch(msg_id, "(RFC822)")
            if status != "OK" or not msg_data:
                continue

            raw_email = msg_data[0][1]  # type: ignore[index]
            msg: Message = email.message_from_bytes(raw_email)

            found_pdf = False
            for part in msg.walk():
                content_type = part.get_content_type()
                filename: str = part.get_filename() or ""

                is_pdf = (
                    content_type == "application/pdf"
                    or filename.lower().endswith(".pdf")
                )
                if not is_pdf:
                    continue

                payload = part.get_payload(decode=True)
                if not payload:
                    continue

                if not filename:
                    filename = f"attachment_{msg_id.decode()}.pdf"

                results.append((filename, payload))  # type: ignore[arg-type]
                found_pdf = True

            if found_pdf:
                # Mark as read only when we actually extracted at least one PDF
                self._conn.store(msg_id, "+FLAGS", "\\Seen")

        return results
