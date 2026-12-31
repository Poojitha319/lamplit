from django.urls import path

from .views import BookDetailView, BookListView, MyBooklistView, RecommendationView

app_name = "api-books"

urlpatterns = [
    path("books/", BookListView.as_view(), name="book-list"),
    path("books/<slug:slug>/", BookDetailView.as_view(), name="book-detail"),
    path("booklist/", MyBooklistView.as_view(), name="booklist"),
    path("recommendations/", RecommendationView.as_view(), name="recommendations"),
]
