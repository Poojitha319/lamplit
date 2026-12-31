from django import forms

from .models import Book, Genres, Review


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = ["title", "author", "genres", "summary", "cover_page"]
        labels = {"cover_page": "Cover image"}
        help_texts = {"cover_page": "Optional. Without one, we make a cover from the title."}
        widgets = {"genres": forms.CheckboxSelectMultiple}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["genres"].queryset = Genres.objects.order_by("genres")


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["review"]
        widgets = {"review": forms.Textarea}
