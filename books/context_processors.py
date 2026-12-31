from django.utils.functional import SimpleLazyObject

from .models import Booklist
from .recommendations import recommend


def book_context(request):
    """Lazy values, so pages that do not use them run no extra queries."""

    def saved_book_ids():
        if not request.user.is_authenticated:
            return set()
        return set(
            Booklist.objects.filter(user=request.user, books__isnull=False)
            .values_list("books", flat=True)
        )

    return {
        "sorted_recomended_books": SimpleLazyObject(lambda: recommend(request.user)),
        "saved_book_ids": SimpleLazyObject(saved_book_ids),
    }
