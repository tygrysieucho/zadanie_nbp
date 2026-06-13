import io
import pdfplumber


class PDFExtractor:
    """Extract plain text from PDF files."""

    def extract_text(self, pdf_bytes: bytes) -> str:
        """Extract all text from a PDF supplied as raw bytes."""
        text_parts: list[str] = []
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text.strip())
        return "\n\n".join(text_parts)

    def extract_from_file(self, path: str) -> str:
        """Extract all text from a PDF file at the given filesystem path."""
        with open(path, "rb") as fh:
            return self.extract_text(fh.read())
