from unittest.mock import Mock, patch

from django.core.cache import cache
from django.urls import reverse

from .api.permissions import IsOwnerOrReadOnly
from .models import Book, Booklist
from .tests import BaseCase

KEY = "/works/OL1W"
FOUND = {"docs": [{
    "key": KEY, "title": "Original title", "author_name": ["R. K. Narayan"], "cover_i": 42,
    "first_publish_year": 1943, "subject_key": ["fantasy_fiction", "something_else"],
    "editions": {"docs": [{"title": "Malgudi Days"}]},
}]}


@patch("books.catalogue.fetch_json", return_value=FOUND)
class FindTests(BaseCase):
    def setUp(self):
        cache.clear()
        self.find, self.save = reverse("books:find"), reverse("books:find_save")

    def test_search_shows_the_matching_edition(self, fetch):
        page = self.client.get(self.find, {"q": "malgudi"})
        self.assertContains(page, "Malgudi Days")
        self.assertContains(page, "covers.openlibrary.org/b/id/42-M.jpg")

    def test_repeating_a_search_uses_the_cache(self, fetch):
        for _ in range(2):
            self.client.get(self.find, {"q": "malgudi"})
        self.assertEqual(fetch.call_count, 1)

    def test_nothing_is_fetched_without_a_real_search(self, fetch):
        for params in ({}, {"q": "***"}, {"genre": "made up"}):
            self.assertEqual(self.client.get(self.find, params).status_code, 200)
        fetch.assert_not_called()

    def test_search_operators_are_removed(self, fetch):
        self.client.get(self.find, {"q": 'key:"x" OR -(y)'})
        self.assertIn("q=key+x+OR+y&", fetch.call_args[0][0])

    def test_genre_page(self, fetch):
        self.assertContains(self.client.get(self.find, {"genre": "Mystery"}), "Mystery, best rated first")

    def test_outage_shows_a_message(self, fetch):
        for error in (TimeoutError(), ValueError()):
            fetch.side_effect = error
            self.assertContains(self.client.get(self.find, {"q": "x"}), "not answering")
        self.client.force_login(self.ravi)
        self.assertRedirects(self.client.post(self.save, {"work_key": KEY}), self.find)
        self.assertFalse(Book.objects.filter(work_key=KEY).exists())

    def test_saving_uses_catalogue_details_not_the_form(self, fetch):
        self.client.force_login(self.ravi)
        self.client.post(self.save, {"work_key": KEY, "title": "Fake", "user": self.asha.pk})
        book = Book.objects.get(work_key=KEY)
        self.assertEqual((book.title, book.user, book.cover_id), ("Malgudi Days", self.ravi, 42))
        self.assertEqual([g.genres for g in book.genres.all()], ["Fantasy"])
        self.assertIn(book, Booklist.objects.get(user=self.ravi).books.all())

    def test_two_readers_share_one_copy(self, fetch):
        for user in (self.ravi, self.asha, self.asha):
            self.client.force_login(user)
            self.client.post(self.save, {"work_key": KEY})
        self.assertEqual(Book.objects.get(work_key=KEY).booklist_set.count(), 2)

    def test_saving_needs_login_and_a_valid_key(self, fetch):
        self.assertIn("/accounts/login/", self.client.post(self.save, {"work_key": KEY}).url)
        self.client.force_login(self.ravi)
        for key in ("", "/works/OL1W OR title:x", "http://evil.example"):
            self.assertEqual(self.client.post(self.save, {"work_key": key}).status_code, 404)
        fetch.assert_not_called()

    def test_no_single_reader_can_change_a_shared_catalogue_book(self, fetch):
        self.client.force_login(self.ravi)
        self.client.post(self.save, {"work_key": KEY})
        book = Book.objects.get(work_key=KEY)
        self.assertNotContains(self.client.get(book.get_absolute_url()), "Delete book")
        for name in ("update", "delete"):
            url = reverse("books:" + name, args=[book.slug])
            self.assertEqual(self.client.post(url, {"title": "Mine"}).status_code, 404)
        self.assertFalse(IsOwnerOrReadOnly().has_object_permission(
            Mock(method="DELETE", user=self.ravi), None, book))
        self.assertTrue(Book.objects.filter(work_key=KEY, title="Malgudi Days").exists())
