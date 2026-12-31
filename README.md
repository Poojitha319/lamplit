# Lamplit

**Find your next book, save it for tonight, and see what other readers thought of it.**

I love reading, but I kept running into the same problem: I couldn't find my next book. I started this project to solve that, left it unfinished, and came back to complete it with help from Claude, an AI assistant.

> **Credit:** Lamplit is built on [django-book-sharing](https://github.com/adilmohak/django-book-sharing) by [Adil Mohak](https://github.com/adilmohak), used under the MIT License. See [What changed in this version](#what-changed-in-this-version) for what is new here.

## What it does

- **Find books:** search Open Library's catalogue by title or author, or browse the best rated books in a genre, then save one in a click
- **Your own additions:** add, edit and delete books the catalogue does not have
- **Ratings and reviews:** rate from 1 to 5 stars, with one editable review per book
- **Booklist:** save books you like
- **Recommendations:** books that share genres with the ones you like
- **Shelf search:** books, readers, news and events already in the app
- **REST API:** books, booklist and recommendations, with token login

## Run it locally

Needs Python 3.9 to 3.12.

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo         # optional: sample books and two demo accounts
python manage.py runserver
```

Open http://127.0.0.1:8000. `seed_demo` prints a login you can use.

Run the tests with `python manage.py test`.

## How recommendations work

They follow simple rules, not machine learning, so every result can be explained:

1. Collect the genres of books in your booklist, plus books you rated 4 or 5.
2. Rank other books by how many of those genres they share, then by average rating.
3. Leave out books you added, saved or already rated.

Visitors see the highest rated books first. The code is in [`books/recommendations.py`](books/recommendations.py).

## API

| Request | What it does | Login |
|---|---|---|
| `POST /api/token/` | Get a token, using your email as `username` | No |
| `GET /api/books/?q=dune` | List or search books | No |
| `POST /api/books/` | Add a book | Yes |
| `GET /api/books/<slug>/` | One book | No |
| `PATCH` or `DELETE /api/books/<slug>/` | Change or delete your own book | Owner |
| `GET /api/booklist/` | Your saved books | Yes |
| `GET /api/recommendations/` | Recommended books | Optional |

Send the token as `Authorization: Token <token>`. Changing or resetting your password cancels it.

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `DJANGO_DEBUG` | `1` | Set to `0` in production |
| `DJANGO_SECRET_KEY` | none | Required when debug is off |
| `DJANGO_ALLOWED_HOSTS` | none | Comma-separated host names |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | none | For example `https://books.example.com` |
| `DJANGO_CORS_ORIGINS` | none | Other sites allowed to call the API |
| `DATABASE_URL` | SQLite file | For example a Postgres URL |
| `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | none | Gmail login. Without it, emails are printed in the terminal |

## What changed in this version

- Added the "Find books" page, using the free [Open Library](https://openlibrary.org) catalogue
- Fixed crashes when saving a review or updating a booklist
- Only the person who added a book can edit it, and deleting needs a confirmed form
- Books and reviews always belong to the logged-in user
- Password reset emails are sent, and weak passwords are rejected
- Email addresses are no longer shown to other users
- Rewrote the recommendations and the REST API
- Redesigned every page, without Bootstrap, jQuery or Facebook scripts
- Added tests and settings through environment variables

## Known limits

- Uploaded covers are stored on the server's disk. Production needs separate media storage.
- Finding new books needs Open Library to be online. Only the search words are sent to it. Results are cached for an hour.
- Genre pages list books available in English. Title and author search covers every language.
- Fonts load from Google Fonts, and catalogue covers from Open Library.
- The news and events page is managed from the admin.

## License

MIT. The original copyright belongs to Adil Mohak. See [LICENSE](LICENSE).
