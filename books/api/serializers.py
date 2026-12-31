from rest_framework import serializers

from books.models import Book, Genres


class BookSerializer(serializers.ModelSerializer):
    url = serializers.HyperlinkedIdentityField(
        view_name="api-books:book-detail", lookup_field="slug"
    )
    added_by = serializers.CharField(source="user.get_full_name", read_only=True)
    genres = serializers.SlugRelatedField(
        slug_field="genres", queryset=Genres.objects.all(), many=True, required=False
    )
    avg_rating = serializers.FloatField(read_only=True)

    class Meta:
        model = Book
        fields = ["url", "slug", "title", "author", "summary", "genres",
                  "cover_page", "avg_rating", "added_by", "timestamp"]
        read_only_fields = ["slug", "timestamp"]
