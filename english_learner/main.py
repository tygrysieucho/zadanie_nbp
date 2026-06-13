import sys
from dotenv import load_dotenv

load_dotenv()

from db.database import DatabaseManager
from processors.email_processor import EmailProcessor
from processors.pdf_extractor import PDFExtractor
from processors.facebook_processor import FacebookProcessor
from processors.content_analyzer import ContentAnalyzer
from learning.flashcard_manager import FlashcardManager
from learning.chatbot import Chatbot
from db.models import Source, Flashcard


def fetch_pdfs_from_email(db: DatabaseManager, analyzer: ContentAnalyzer):
    print("\n[Email] Łączę się ze skrzynką pocztową...")
    processor = EmailProcessor()
    extractor = PDFExtractor()
    try:
        processor.connect()
        pdfs = processor.fetch_new_pdfs()
        if not pdfs:
            print("[Email] Brak nowych PDF-ów.")
        for filename, pdf_bytes in pdfs:
            print(f"[Email] Przetwarzam: {filename}")
            text = extractor.extract_text(pdf_bytes)
            if not text.strip():
                print(f"  Pominięto — nie udało się wyodrębnić tekstu.")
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
            print(f"  Dodano {len(cards_data)} fiszek z '{filename}'.")
        processor.disconnect()
    except Exception as e:
        print(f"[Email] Błąd: {e}")


def fetch_facebook_video(db: DatabaseManager, analyzer: ContentAnalyzer):
    url = input("\nPodaj URL filmu z Facebooka: ").strip()
    if not url:
        print("Brak URL — anulowano.")
        return
    print("[Facebook] Pobieranie i transkrypcja...")
    fb = FacebookProcessor()
    try:
        transcript = fb.download_and_transcribe(url)
        if not transcript.strip():
            print("[Facebook] Nie udało się uzyskać transkrypcji.")
            return
        source = Source(type="facebook_video", title=url, url_or_path=url, content_text=transcript)
        source_id = db.save_source(source)
        cards_data = analyzer.analyze(transcript, url)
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
        print(f"[Facebook] Dodano {len(cards_data)} fiszek z transkrypcji.")
    except Exception as e:
        print(f"[Facebook] Błąd: {e}")


def run_flashcard_session(manager: FlashcardManager):
    print("\n=== Sesja powtórek ===")
    cards = manager.get_due_cards(limit=20)
    if not cards:
        print("Brak fiszek do powtórzenia. Dodaj materiały lub sprawdź jutro.")
        return
    print(f"Do powtórzenia: {len(cards)} fiszek\n")
    for i, card in enumerate(cards, 1):
        print(f"[{i}/{len(cards)}] {card.card_type.upper()} ({card.difficulty})")
        print(f"  PRZÓD: {card.front}")
        input("  Naciśnij Enter, aby zobaczyć odpowiedź...")
        print(f"  TYŁ:   {card.back}")
        if card.context_sentence:
            print(f"  Przykład: {card.context_sentence}")
        while True:
            try:
                rating = int(input("  Oceń (1=zupełnie nie pamiętam .. 5=doskonale): "))
                if 1 <= rating <= 5:
                    break
                print("  Podaj ocenę od 1 do 5.")
            except ValueError:
                print("  Podaj liczbę.")
        manager.record_review(card.id, rating)
        print()
    print("Sesja zakończona!")


def run_chatbot_session(db: DatabaseManager):
    print("\n=== Chatbot konwersacyjny ===")
    topics = db.get_all_topics()
    if topics:
        print("Dostępne tematy (na podstawie Twoich materiałów):")
        for i, t in enumerate(topics[:10], 1):
            print(f"  {i}. {t}")
        topic_input = input("Wybierz numer tematu lub wpisz własny: ").strip()
        try:
            idx = int(topic_input) - 1
            topic = topics[idx] if 0 <= idx < len(topics) else topic_input
        except ValueError:
            topic = topic_input
    else:
        topic = input("Podaj temat rozmowy (np. 'business English'): ").strip()

    if not topic:
        topic = "general English conversation"

    bot = Chatbot(db)
    session = bot.start_session(topic)
    print(f"\nRozmawiasz z chatbotem na temat: '{topic}'")
    print("Wpisz 'quit' lub 'koniec', aby zakończyć.\n")

    while True:
        user_input = input("Ty: ").strip()
        if user_input.lower() in ("quit", "koniec", "exit"):
            bot.save_session(session)
            print("Sesja zapisana. Do zobaczenia!")
            break
        if not user_input:
            continue
        response = bot.chat(session, user_input)
        print(f"\nChatbot: {response}\n")


def show_stats(manager: FlashcardManager):
    stats = manager.get_stats()
    by_diff = stats.get("by_difficulty", {})
    print("\n=== Statystyki ===")
    print(f"  Wszystkich fiszek:    {stats['total_cards']}")
    print(f"  Do powtórki dziś:     {stats['due_today']}")
    print(f"  Łatwe:                {by_diff.get('easy', 0)}")
    print(f"  Średnie:              {by_diff.get('medium', 0)}")
    print(f"  Trudne:               {by_diff.get('hard', 0)}")


def main():
    db = DatabaseManager()
    db.init_db()
    analyzer = ContentAnalyzer()
    manager = FlashcardManager(db)

    menu = (
        "\n=== English Learner ===\n"
        "1. Pobierz PDF-y z maila\n"
        "2. Dodaj film z Facebooka (podaj URL)\n"
        "3. Ucz się - sesja powtórek (fiszki)\n"
        "4. Rozmawiaj z chatbotem\n"
        "5. Statystyki\n"
        "6. Wyjście\n"
        "Wybór: "
    )

    while True:
        choice = input(menu).strip()
        if choice == "1":
            fetch_pdfs_from_email(db, analyzer)
        elif choice == "2":
            fetch_facebook_video(db, analyzer)
        elif choice == "3":
            run_flashcard_session(manager)
        elif choice == "4":
            run_chatbot_session(db)
        elif choice == "5":
            show_stats(manager)
        elif choice == "6":
            print("Do widzenia!")
            sys.exit(0)
        else:
            print("Nieznana opcja. Wybierz 1-6.")


if __name__ == "__main__":
    main()
