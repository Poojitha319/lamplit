from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import generic
from django.views.decorators.http import require_POST

from .forms import BookForm, ReviewForm
from .models import Book, Booklist, Review


def redirect_back(request, fallback):
    """Go to the form's "next" page, but only if it is on this site."""
    next_url = request.POST.get("next", "")
    if url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(next_url)
    return redirect(fallback)


class BookListView(generic.ListView):
    template_name = "books/book_list.html"

    def get_queryset(self):
        books = Book.objects.select_related("user").prefetch_related("genres", "ratings")
        return sorted(books, key=lambda book: book.avg_rating, reverse=True)


class BookDetailView(generic.DetailView):
    model = Book

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        book, user = self.object, self.request.user
        context["is_owner"] = book.is_owner(user)
        context["reviews"] = book.book_review.select_related("user").order_by("-timestamp")
        context["related_books"] = (
            Book.objects.filter(user=book.user)
            .exclude(pk=book.pk)
            .prefetch_related("genres", "ratings")
        )
        context["is_reviewed"] = (
            user.is_authenticated and book.book_review.filter(user=user).exists()
        )
        return context


class BookCreateView(LoginRequiredMixin, generic.CreateView):
    model = Book
    form_class = BookForm
    template_name = "books/book_form.html"

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class BookUpdateView(LoginRequiredMixin, generic.UpdateView):
    form_class = BookForm
    template_name = "books/book_form.html"

    def get_queryset(self):
        return Book.objects.filter(user=self.request.user)


@login_required
@require_POST
def delete_book(request, slug):
    get_object_or_404(Book, slug=slug, user=request.user).delete()
    messages.success(request, "Book deleted.")
    return redirect("accounts:user_profile")


@login_required
def user_booklist(request):
    booklist = Booklist.objects.for_user(request.user)
    return render(request, "books/user_booklist.html", {"booklist": booklist})


@login_required
@require_POST
def user_booklist_update(request):
    """Add the book to the user's booklist, or remove it if it is already there."""
    book = get_object_or_404(Book, pk=request.POST.get("book_id") or 0)
    books = Booklist.objects.for_user(request.user).books
    added = not books.filter(pk=book.pk).exists()
    if added:
        books.add(book)
    else:
        books.remove(book)
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({"added": added})
    return redirect_back(request, "books:user_booklist")


@login_required
@require_POST
def review_create(request):
    """Save a review. Reviewing the same book again updates the first review."""
    book = get_object_or_404(Book, pk=request.POST.get("book") or 0)
    form = ReviewForm(request.POST)
    if form.is_valid():
        Review.objects.update_or_create(
            user=request.user, book=book, defaults={"review": form.cleaned_data["review"]}
        )
        messages.success(request, "Review saved.")
    else:
        messages.error(request, "Please write something before submitting your review.")
    return redirect_back(request, book)


@login_required
def review_update_view(request, slug):
    review = get_object_or_404(Review, book__slug=slug, user=request.user)
    form = ReviewForm(request.POST or None, instance=review)
    if form.is_valid():
        form.save()
        messages.success(request, "Review updated.")
        return redirect("books:detail", slug=slug)
    return render(request, "books/review_form.html", {"form": form})
