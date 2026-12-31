from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import generic
from django.views.decorators.http import require_POST

from . import catalogue
from .forms import BookForm, ReviewForm
from .models import Book, Booklist, Genres, Review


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
        context["is_owner"] = self.object.can_be_changed_by(self.request.user)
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
        return Book.objects.filter(user=self.request.user, work_key=None)


@login_required
@require_POST
def delete_book(request, slug):
    get_object_or_404(Book, slug=slug, user=request.user, work_key=None).delete()
    messages.success(request, "Book deleted.")
    return redirect("accounts:user_profile")


def find_books(request):
    """Search Open Library, or browse its best rated books in one genre."""
    query = request.GET.get("q", "").strip()
    choice = request.GET.get("genre", "")
    results, failed = [], False
    try:
        if query:
            results = catalogue.search(query)
        elif choice in catalogue.CHOICES:
            results = catalogue.browse(choice)
    except catalogue.CatalogueError:
        failed = True
    here = {
        book.work_key: book
        for book in Book.objects.filter(work_key__in=[b["work_key"] for b in results])
    }
    return render(request, "books/find.html", {
        "query": query,
        "choice": "" if query else choice,
        "choices": catalogue.CHOICES,
        "results": [{**book, "here": here.get(book["work_key"])} for book in results],
        "failed": failed,
    })


@login_required
@require_POST
def save_found_book(request):
    """Put a catalogue book on the shared shelf, if it is new, and in the user's booklist."""
    work_key = request.POST.get("work_key", "")
    book = Book.objects.filter(work_key=work_key).first() if work_key else None
    if book is None:
        try:
            found = catalogue.get(work_key)
        except catalogue.CatalogueError:
            messages.error(request, "Open Library is not answering, so the book was not saved. Try again soon.")
            return redirect_back(request, "books:find")
        if found is None:
            raise Http404
        book, created = Book.objects.get_or_create(work_key=found["work_key"], defaults={
            "title": found["title"],
            "author": found["author"],
            "cover_id": found["cover_id"],
            "user": request.user,
        })
        if created:
            book.genres.set(Genres.objects.filter(genres__in=found["genres"]))
    Booklist.objects.for_user(request.user).books.add(book)
    messages.success(request, "Saved to your booklist.")
    return redirect(book)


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
