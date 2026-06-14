"""
Test end-to-end: mail -> PDF -> analiza Claude -> fiszki -> baza danych
Uruchom: python test_pipeline.py
"""
import os
import sys
import json
import tempfile

from dotenv import load_dotenv
load_dotenv()

PASS = "\033[32m[OK]\033[0m"
FAIL = "\033[31m[BŁĄD]\033[0m"
INFO = "\033[33m[INFO]\033[0m"


def check_env():
    print("\n=== 1. Sprawdzanie konfiguracji (.env) ===")
    required = {
        "ANTHROPIC_API_KEY": os.getenv("ANTHROPIC_API_KEY"),
        "EMAIL_USER": os.getenv("EMAIL_USER"),
        "EMAIL_PASSWORD": os.getenv("EMAIL_PASSWORD"),
    }
    all_ok = True
    for key, val in required.items():
        if val:
            masked = val[:6] + "***" if len(val) > 6 else "***"
            print(f"  {PASS} {key} = {masked}")
        else:
            print(f"  {FAIL} {key} — brak wartości w .env")
            all_ok = False
    return all_ok


def test_pdf_extraction():
    print("\n=== 2. Ekstrakcja tekstu z PDF ===")
    try:
        import pdfplumber
        # Tworzymy minimalny PDF w pamięci do testu
        # Używamy prostego tekstu jako fallback gdy nie ma reportlab
        try:
            import io
            # Próba stworzenia testowego PDF przez pdfplumber z bajtem testowym
            # Zamiast tego testujemy z przykładowym PDF-em jeśli istnieje
            test_pdfs = [f for f in os.listdir(".") if f.endswith(".pdf")]
            if test_pdfs:
                with open(test_pdfs[0], "rb") as f:
                    pdf_bytes = f.read()
                with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                    text = "\n".join(p.extract_text() or "" for p in pdf.pages)
                print(f"  {PASS} Wyodrębniono {len(text)} znaków z '{test_pdfs[0]}'")
                return text[:3000]
            else:
                # Używamy modułu processors
                sys.path.insert(0, ".")
                from processors.pdf_extractor import PDFExtractor
                extractor = PDFExtractor()
                # Testowy tekst angielski
                sample_text = (
                    "The quick brown fox jumps over the lazy dog. "
                    "Artificial intelligence is transforming the way we work and communicate. "
                    "Machine learning algorithms can identify patterns in large datasets. "
                    "It's crucial to leverage your strengths and mitigate weaknesses. "
                    "The deadline is approaching, so we need to pick up the pace. "
                    "She was over the moon when she got the promotion. "
                    "Let's touch base tomorrow to discuss the quarterly report. "
                    "The project is behind schedule, but we're on the right track. "
                    "I'll keep you in the loop regarding any updates. "
                    "We need to think outside the box to solve this problem."
                )
                print(f"  {INFO} Brak pliku PDF — używam przykładowego tekstu angielskiego ({len(sample_text)} znaków)")
                return sample_text
        except Exception as e:
            print(f"  {FAIL} {e}")
            return None
    except ImportError:
        print(f"  {FAIL} Brak biblioteki pdfplumber. Uruchom: pip install pdfplumber")
        return None


def test_email_connection():
    print("\n=== 3. Połączenie z mailem (IMAP) ===")
    try:
        sys.path.insert(0, ".")
        from processors.email_processor import EmailProcessor
        ep = EmailProcessor()
        ep.connect()
        print(f"  {PASS} Połączono z {os.getenv('EMAIL_HOST', 'imap.gmail.com')}")
        pdfs = ep.fetch_new_pdfs()
        print(f"  {PASS} Znaleziono {len(pdfs)} nowych PDF-ów w skrzynce")
        ep.disconnect()
        return pdfs
    except Exception as e:
        print(f"  {FAIL} {e}")
        if "AUTHENTICATE" in str(e) or "authentication" in str(e).lower():
            print(f"  {INFO} Wskazówka: dla Gmail włącz 'Hasło do aplikacji' w ustawieniach konta Google")
        return []


def test_claude_analysis(text: str):
    print("\n=== 4. Analiza Claude API → fiszki ===")
    if not os.getenv("ANTHROPIC_API_KEY"):
        print(f"  {FAIL} Brak ANTHROPIC_API_KEY — pomijam")
        return []
    try:
        sys.path.insert(0, ".")
        from processors.content_analyzer import ContentAnalyzer
        analyzer = ContentAnalyzer()
        cards = analyzer.analyze(text, "Test PDF")
        print(f"  {PASS} Wygenerowano {len(cards)} fiszek")
        for i, c in enumerate(cards[:3], 1):
            print(f"\n  [{i}] Typ: {c.get('card_type','?')} | Trudność: {c.get('difficulty','?')}")
            print(f"       PRZÓD: {c.get('front','?')}")
            print(f"       TYŁ:   {c.get('back','?')}")
            if c.get('context_sentence'):
                print(f"       Przykład: {c.get('context_sentence')}")
        if len(cards) > 3:
            print(f"\n  ... i {len(cards)-3} więcej fiszek")
        return cards
    except Exception as e:
        print(f"  {FAIL} {e}")
        return []


def test_database(cards: list):
    print("\n=== 5. Zapis do bazy danych ===")
    try:
        sys.path.insert(0, ".")
        from db.database import DatabaseManager
        from db.models import Source, Flashcard
        db = DatabaseManager()
        db.init_db()

        source = Source(type="email_pdf", title="Test PDF", url_or_path="", content_text="test")
        source_id = db.save_source(source)
        print(f"  {PASS} Zapisano źródło (id={source_id})")

        saved = 0
        for c in cards:
            card = Flashcard(
                source_id=source_id,
                front=c["front"],
                back=c["back"],
                context_sentence=c.get("context_sentence", ""),
                difficulty=c.get("difficulty", "medium"),
                card_type=c.get("card_type", "vocabulary"),
            )
            db.save_flashcard(card)
            saved += 1

        due = db.get_due_cards(limit=50)
        print(f"  {PASS} Zapisano {saved} fiszek — do powtórki teraz: {len(due)}")
        return True
    except Exception as e:
        print(f"  {FAIL} {e}")
        return False


def full_email_pdf_flow():
    print("\n=== PEŁNY PRZEPŁYW: mail → PDF → fiszki ===")
    try:
        sys.path.insert(0, ".")
        from processors.email_processor import EmailProcessor
        from processors.pdf_extractor import PDFExtractor
        from processors.content_analyzer import ContentAnalyzer
        from db.database import DatabaseManager
        from db.models import Source, Flashcard

        db = DatabaseManager()
        db.init_db()
        analyzer = ContentAnalyzer()
        extractor = PDFExtractor()
        ep = EmailProcessor()

        ep.connect()
        pdfs = ep.fetch_new_pdfs()
        ep.disconnect()

        if not pdfs:
            print(f"  {INFO} Brak nowych PDF-ów w skrzynce dzisiaj")
            return

        total_cards = 0
        for filename, pdf_bytes in pdfs:
            text = extractor.extract_text(pdf_bytes)
            if not text.strip():
                print(f"  {INFO} Pominięto '{filename}' — pusty tekst")
                continue
            source = Source(type="email_pdf", title=filename, url_or_path="", content_text=text)
            source_id = db.save_source(source)
            cards_data = analyzer.analyze(text, filename)
            for c in cards_data:
                card = Flashcard(
                    source_id=source_id,
                    front=c["front"],
                    back=c["back"],
                    context_sentence=c.get("context_sentence", ""),
                    difficulty=c.get("difficulty", "medium"),
                    card_type=c.get("card_type", "vocabulary"),
                )
                db.save_flashcard(card)
            total_cards += len(cards_data)
            print(f"  {PASS} '{filename}' → {len(cards_data)} fiszek")

        print(f"\n  {PASS} Łącznie dodano {total_cards} fiszek gotowych do nauki")
    except Exception as e:
        print(f"  {FAIL} {e}")


if __name__ == "__main__":
    print("=" * 50)
    print("  TEST SYSTEMU NAUKI ANGIELSKIEGO")
    print("=" * 50)

    env_ok = check_env()
    text = test_pdf_extraction()
    pdfs = test_email_connection()

    if pdfs:
        # Jeśli są prawdziwe PDF-y z maila — użyj ich do analizy
        from processors.pdf_extractor import PDFExtractor
        ext = PDFExtractor()
        text = ext.extract_text(pdfs[0][1]) or text
        print(f"\n  {INFO} Używam tekstu z pierwszego PDF-a z maila")

    if text:
        cards = test_claude_analysis(text)
        if cards:
            test_database(cards)

    if env_ok and pdfs:
        full_email_pdf_flow()

    print("\n" + "=" * 50)
    print("  Uruchom 'python main.py' aby korzystać z systemu")
    print("=" * 50 + "\n")
