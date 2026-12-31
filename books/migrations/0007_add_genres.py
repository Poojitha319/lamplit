from django.db import migrations

GENRES = [
    "Art", "Biography", "Business", "Children's", "Christian", "Classics", "Comics",
    "Cookbooks", "Ebooks", "Fantasy", "Fiction", "Graphic Novels", "Historical Fiction",
    "History", "Horror", "Memoir", "Music", "Mystery", "Nonfiction", "Poetry",
    "Psychology", "Romance", "Science", "Science Fiction", "Self Help", "Sports",
    "Thriller", "Travel", "Young Adult",
]


def add_genres(apps, schema_editor):
    Genres = apps.get_model("books", "Genres")
    for name in GENRES:
        if not Genres.objects.filter(genres=name).exists():
            Genres.objects.create(genres=name)


class Migration(migrations.Migration):
    dependencies = [("books", "0006_alter_review_unique_together")]
    operations = [migrations.RunPython(add_genres, migrations.RunPython.noop)]
