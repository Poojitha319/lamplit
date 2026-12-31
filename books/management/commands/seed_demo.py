from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from star_ratings.models import Rating

from books.models import Book, Booklist, Genres, Review

PASSWORD = "demo-reader-pass-2027"
BOOKS = [
    # title, author, genres, demo score
    ("The Hobbit", "J.R.R. Tolkien", ["Fantasy", "Classics"], 5),
    ("A Wizard of Earthsea", "Ursula K. Le Guin", ["Fantasy", "Young Adult"], 4),
    ("Dune", "Frank Herbert", ["Science Fiction", "Classics"], 5),
    ("The Time Machine", "H.G. Wells", ["Science Fiction", "Classics"], 4),
    ("Pride and Prejudice", "Jane Austen", ["Romance", "Classics"], 5),
    ("The Hound of the Baskervilles", "Arthur Conan Doyle", ["Mystery", "Classics"], 4),
    ("Murder on the Orient Express", "Agatha Christie", ["Mystery"], 5),
    ("Dracula", "Bram Stoker", ["Horror", "Classics"], 3),
    ("A Brief History of Time", "Stephen Hawking", ["Science", "Nonfiction"], 4),
    ("Gitanjali", "Rabindranath Tagore", ["Poetry", "Classics"], 5),
]


class Command(BaseCommand):
    help = "Add sample books and two demo accounts for local use. Safe to run again."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo accounts have a public password, so this only runs with DEBUG on.")
        User = get_user_model()
        users = []
        for email, name in (("asha@demo.local", "Asha"), ("ravi@demo.local", "Ravi")):
            user = User.objects.filter(email=email).first()
            users.append(user or User.objects.create_user(email, PASSWORD, name=name))
        asha, ravi = users
        for title, author, genres, score in BOOKS:
            book, created = Book.objects.get_or_create(
                title=title, user=asha, defaults={"author": author}
            )
            if created:
                book.genres.set([Genres.objects.get_or_create(genres=g)[0] for g in genres])
                Rating.objects.rate(book, score, user=asha)
        Booklist.objects.for_user(ravi).books.add(Book.objects.get(title="The Hobbit", user=asha))
        for title, user, text in (
            ("Dune", ravi, "Took me fifty pages to settle in. After that I missed my bus stop twice."),
            ("Gitanjali", asha, "Short enough to read in an evening. I keep going back to it anyway."),
        ):
            Review.objects.get_or_create(
                user=user, book=Book.objects.get(title=title, user=asha), defaults={"review": text}
            )
        self.stdout.write("Ready. Log in as ravi@demo.local with password " + PASSWORD)
