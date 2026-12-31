from rest_framework import generics
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly

from books.models import Book
from books.recommendations import recommend

from .permissions import IsOwnerOrReadOnly
from .serializers import BookSerializer


class BookListView(generics.ListCreateAPIView):
    serializer_class = BookSerializer

    def get_queryset(self):
        books = Book.objects.search(self.request.query_params.get("q"))
        return books.select_related("user").prefetch_related("genres", "ratings")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class BookDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Book.objects.select_related("user")
    serializer_class = BookSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]
    lookup_field = "slug"


class MyBooklistView(generics.ListAPIView):
    serializer_class = BookSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Book.objects.filter(booklist__user=self.request.user).distinct()


class RecommendationView(generics.ListAPIView):
    serializer_class = BookSerializer
    pagination_class = None

    def get_queryset(self):
        return recommend(self.request.user)
