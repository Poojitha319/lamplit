"""Find books in Open Library, a free public catalogue (https://openlibrary.org).

Only the search words or genre are sent. Nothing about the reader is.
"""
import json
import re
from hashlib import sha256
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.core.cache import cache

from .models import GENRE_CLOTH, cover_image_url

SEARCH_URL = "https://openlibrary.org/search.json"
FIELDS = "key,title,author_name,cover_i,first_publish_year,subject_key,editions,editions.title"
WORK_KEY = re.compile(r"^/works/OL\d+W$")
TIMEOUT_SECONDS = 8
CACHE_SECONDS = 60 * 60

# Our genre names and the matching Open Library subjects.
SUBJECTS = {
    "Mystery": "detective_and_mystery_stories",
    "Fantasy": "fantasy_fiction",
    "Science Fiction": "science_fiction",
    "Romance": "romance_fiction",
    "Thriller": "suspense_fiction",
    "Horror": "horror_tales",
    "Historical Fiction": "historical_fiction",
    "Classics": "classic_literature",
    "Poetry": "poetry",
    "Memoir": "autobiography",
    "Science": "popular_science",
}
# Shown as choices too, but not genres in this app.
PLACES = {"Set in India": "india_fiction"}
CHOICES = {**SUBJECTS, **PLACES}


class CatalogueError(Exception):
    """Open Library could not be reached or sent something unexpected."""


def fetch_json(url):
    request = Request(url, headers={"User-Agent": "lamplit-book-app"})
    with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.load(response)


def _to_book(doc):
    # A translated work is listed under its original title, so prefer the matching edition's.
    editions = (doc.get("editions") or {}).get("docs") or [{}]
    subjects = set(doc.get("subject_key") or [])
    genres = [name for name, subject in SUBJECTS.items() if subject in subjects]
    cloths = [GENRE_CLOTH[name] for name in genres if name in GENRE_CLOTH]
    return {
        "work_key": doc["key"],
        "title": (editions[0].get("title") or doc["title"])[:120],
        "author": ", ".join((doc.get("author_name") or [])[:2])[:120],
        "year": doc.get("first_publish_year"),
        "cover_id": doc.get("cover_i"),
        "cover_url": cover_image_url(doc.get("cover_i")),
        "genres": genres,
        "cloth": cloths[0] if cloths else 0,
    }


def _search(query, **params):
    url = SEARCH_URL + "?" + urlencode({"q": query, "fields": FIELDS, "limit": 20, **params})
    cache_key = "catalogue-" + sha256(url.encode()).hexdigest()
    books = cache.get(cache_key)
    if books is None:
        try:
            books = [_to_book(doc) for doc in fetch_json(url)["docs"]]
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise CatalogueError(str(error)) from error
        cache.set(cache_key, books, CACHE_SECONDS)
    return books


def search(text):
    """Books matching a title or author."""
    words = " ".join(re.sub(r"[^\w\s']", " ", text).split())  # drop search operators
    return _search(words[:200]) if words else []


def browse(choice):
    """The best rated books available in English for one of CHOICES."""
    return _search("subject_key:{} language:eng".format(CHOICES[choice]), sort="rating")


def get(work_key):
    """One book by its key, or None. Saving uses this, so a form cannot fake the details."""
    if not WORK_KEY.match(work_key):
        return None
    books = _search("key:" + work_key)
    return books[0] if books else None
