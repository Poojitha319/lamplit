from autoslug import AutoSlugField
from django.conf import settings
from django.contrib.contenttypes.fields import GenericRelation
from django.db import models
from django.db.models import Q
from django.urls import reverse
from star_ratings.models import Rating


# Cloth colours for spines and covers, matching .cloth-0 to .cloth-5 in style.css.
# Broad labels such as "Classics" are left out, so a more specific genre decides.
CLOTH = {
    0: ("Science Fiction", "Science", "Business", "Psychology", "Sports"),
    1: ("Mystery", "Children's", "Cookbooks", "Travel", "Self Help"),
    2: ("Romance", "Comics", "Graphic Novels", "Music", "Art"),
    3: ("Fantasy", "Young Adult", "Christian"),
    4: ("Poetry", "Biography", "Memoir"),
    5: ("Horror", "Thriller", "History", "Historical Fiction"),
}
GENRE_CLOTH = {genre: colour for colour, genres in CLOTH.items() for genre in genres}


def cover_image_url(cover_id):
    """A cover picture hosted by Open Library."""
    return "https://covers.openlibrary.org/b/id/{}-M.jpg".format(cover_id) if cover_id else ""


class Genres(models.Model):
    genres = models.CharField(max_length=120)

    def __str__(self):
        return "{0}".format(self.genres)


class BookManager(models.Manager):
    def search(self, query=None):
        qs = self.get_queryset()
        if query is not None:
            or_lookup = (Q(title__icontains=query) | 
                         Q(summary__icontains=query)| 
                         Q(slug__icontains=query)| 
                         Q(author__icontains=query)|
                         Q(timestamp__icontains=query)
                        )
            qs = qs.filter(or_lookup).distinct() # distinct() is often necessary with Q lookups
        return qs


class Book(models.Model):
    title = models.CharField(max_length=120)
    slug = AutoSlugField(populate_from='title', unique=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    author = models.CharField(max_length=120, blank=True, null=True)
    summary = models.TextField(blank=True, null=True)
    genres = models.ManyToManyField(Genres, blank=True)
    cover_page = models.ImageField(upload_to='cover_pages/%Y/%m/%d', default='default_book_cover.png')
    # Set when the book was found in Open Library
    work_key = models.CharField(max_length=40, unique=True, null=True, blank=True, editable=False)
    cover_id = models.PositiveIntegerField(null=True, blank=True, editable=False)
    timestamp = models.DateTimeField(auto_now_add=True)
    ratings = GenericRelation(Rating, related_query_name='books')

    objects = BookManager()


    def __str__(self):
        return "{0}".format(self.title)

    def get_absolute_url(self):
        return reverse('books:detail', kwargs={'slug': self.slug})
    
    def is_owner(self, user):
        return self.user == user
    
    @property
    def avg_rating(self):
        ratings = list(self.ratings.all())  # uses prefetched ratings when available
        return ratings[0].average if ratings else 0

    def can_be_changed_by(self, user):
        """Catalogue books are shared by every reader, so nobody can edit or delete them."""
        return self.user_id == user.pk and not self.work_key

    @property
    def cover_url(self):
        """An uploaded cover, or the catalogue's. Empty means we draw one from the title."""
        if self.cover_page and self.cover_page.name != "default_book_cover.png":
            return self.cover_page.url
        return cover_image_url(self.cover_id)

    @property
    def cloth(self):
        """Colour number (0-5) for the spine and cover. Books in one genre share a colour."""
        colours = (GENRE_CLOTH.get(genre.genres) for genre in self.genres.all())
        return next((colour for colour in colours if colour is not None), 0)

    class Meta:
        ordering = ['-timestamp']


class Review(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="book_review")
    review = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [['user', 'book']]


class BooklistManager(models.Manager):
    def for_user(self, user):
        """Return the user's booklist, creating it the first time."""
        return self.filter(user=user).first() or self.create(user=user)


class Booklist(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE)
    books = models.ManyToManyField(Book, blank=True)

    objects = BooklistManager()

    def get_absolute_url(self):
        return reverse('books:user_booklist')
