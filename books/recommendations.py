"""Rule-based recommendations: shared genres first, then average rating.

There is no machine learning here. The order can always be explained:
1. Collect the genres of books in the user's booklist, plus books they rated 4 or 5.
2. Rank other books by how many of those genres they share, then by average rating.
3. Leave out books the user added, saved or already rated.

Visitors, and members without any history, see the highest rated books first.
"""
from decimal import Decimal

from django.db.models import Count, DecimalField, Max, Q, Value
from django.db.models.functions import Coalesce

from .models import Book, Genres

LIKED_SCORE = 4


def recommend(user, limit=15):
    books = Book.objects.select_related("user").prefetch_related("genres", "ratings").annotate(
        rating=Coalesce(
            Max("ratings__average"),
            Value(Decimal("0")),
            output_field=DecimalField(max_digits=6, decimal_places=3),
        )
    )
    if not user.is_authenticated:
        return list(books.order_by("-rating", "-timestamp")[:limit])

    saved = Q(booklist__user=user)
    liked = Q(ratings__user_ratings__user=user, ratings__user_ratings__score__gte=LIKED_SCORE)
    rated = Q(ratings__user_ratings__user=user)

    liked_genres = Genres.objects.filter(book__in=Book.objects.filter(saved | liked))
    known_books = Book.objects.filter(saved | rated | Q(user=user)).order_by().values("pk")

    return list(
        books.exclude(pk__in=known_books)
        .annotate(shared=Count("genres", filter=Q(genres__in=liked_genres), distinct=True))
        .order_by("-shared", "-rating", "-timestamp")[:limit]
    )
