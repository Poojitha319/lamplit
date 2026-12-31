import re

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse
from rest_framework.authtoken.models import Token
from star_ratings.models import Rating

from .models import Book, Booklist, Genres, Review

User = get_user_model()
PASSWORD = "a-long-test-passphrase-91"


class BaseCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.asha = User.objects.create_user("asha@example.com", PASSWORD, name="Asha")
        cls.ravi = User.objects.create_user("ravi@example.com", PASSWORD, name="Ravi")
        cls.fantasy = Genres.objects.get(genres="Fantasy")
        cls.history = Genres.objects.get(genres="History")
        cls.dragons = cls.add_book("Dragons", cls.asha, cls.fantasy)
        cls.wizards = cls.add_book("Wizards", cls.asha, cls.fantasy)
        cls.empires = cls.add_book("Empires", cls.asha, cls.history)

    @staticmethod
    def add_book(title, user, *genres):
        book = Book.objects.create(title=title, user=user, author="Someone")
        book.genres.set(genres)
        return book


class PageTests(BaseCase):
    def test_public_pages_load(self):
        for name in ("pages:home", "pages:about", "pages:contact", "pages:news_events",
                     "books:books", "books:recommendation", "accounts:login",
                     "accounts:create_account", "password_reset"):
            with self.subTest(name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)
        self.assertContains(self.client.get(reverse("searchs:query"), {"q": "dragon"}), "Dragons")
        self.assertEqual(self.client.get(self.dragons.get_absolute_url()).status_code, 200)

    def test_member_pages_load_on_first_visit(self):
        for name in ("books:user_booklist", "accounts:user_profile", "books:create",
                     "accounts:update_account", "accounts:change_password"):
            with self.subTest(name):
                self.client.force_login(self.ravi)
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)
                Booklist.objects.all().delete()

    def test_missing_book_is_404(self):
        self.assertEqual(self.client.get("/books/nope/detail/").status_code, 404)

    def test_empty_contact_form_shows_no_errors(self):
        self.assertFalse(self.client.get(reverse("pages:contact")).context["form"].errors)

    def test_default_avatar_does_not_need_media_storage(self):
        self.assertEqual(self.ravi.avatar_url, "/static/img/default-avatar.png")
        self.ravi.image = "user_profile_pic/me.png"
        self.assertEqual(self.ravi.avatar_url, "/media/user_profile_pic/me.png")

    def test_emails_are_not_shown_publicly(self):
        self.client.force_login(self.ravi)
        Booklist.objects.create(user=self.asha).books.add(self.dragons)
        for url in (self.dragons.get_absolute_url(), self.asha.get_absolute_url):
            self.assertNotContains(self.client.get(url), "asha@example.com")


class BookTests(BaseCase):
    form = {"title": "New title", "author": "A", "summary": "S"}

    def test_create_requires_login(self):
        response = self.client.post(reverse("books:create"), {**self.form, "user": self.asha.pk})
        self.assertIn("/accounts/login/", response.url)

    def test_created_book_belongs_to_the_logged_in_user(self):
        self.client.force_login(self.ravi)
        self.client.post(reverse("books:create"), {**self.form, "user": self.asha.pk})
        self.assertEqual(Book.objects.get(title="New title").user, self.ravi)

    def test_only_the_owner_can_edit(self):
        url = reverse("books:update", args=[self.dragons.slug])
        self.client.force_login(self.ravi)
        self.assertEqual(self.client.post(url, {**self.form, "user": self.ravi.pk}).status_code, 404)
        self.client.force_login(self.asha)
        self.client.post(url, {**self.form, "user": self.asha.pk})
        self.dragons.refresh_from_db()
        self.assertEqual((self.dragons.title, self.dragons.user), ("New title", self.asha))

    def test_opening_a_link_never_deletes_a_book(self):
        url = reverse("books:delete", args=[self.dragons.slug])
        self.client.force_login(self.asha)
        self.client.get(url)
        self.assertTrue(Book.objects.filter(pk=self.dragons.pk).exists())

    def test_only_the_owner_can_delete(self):
        url = reverse("books:delete", args=[self.dragons.slug])
        self.client.force_login(self.ravi)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.client.force_login(self.asha)
        self.client.post(url)
        self.assertFalse(Book.objects.filter(pk=self.dragons.pk).exists())


class ReviewTests(BaseCase):
    def post(self, text="Loved it", **extra):
        return self.client.post(reverse("books:review_create"), {
            "book": self.dragons.pk, "review": text, "user": self.ravi.pk,
            "next": self.dragons.get_absolute_url(), **extra})

    def test_review_is_saved_for_the_logged_in_user(self):
        self.client.force_login(self.ravi)
        self.assertRedirects(self.post(user=self.asha.pk), self.dragons.get_absolute_url())
        self.assertEqual(Review.objects.get().user, self.ravi)

    def test_reviewing_twice_updates_the_first_review(self):
        self.client.force_login(self.ravi)
        self.post()
        self.post("Even better the second time")
        self.assertEqual(Review.objects.get().review, "Even better the second time")

    def test_anonymous_cannot_review(self):
        self.post()
        self.assertFalse(Review.objects.exists())

    def test_does_not_redirect_to_other_sites(self):
        self.client.force_login(self.ravi)
        self.assertNotIn("evil.example", self.post(next="https://evil.example/").url)

    def test_edit_review(self):
        self.client.force_login(self.ravi)
        self.post()
        self.client.post(reverse("books:review_update", args=[self.dragons.slug]),
                         {"review": "Edited", "user": self.ravi.pk, "book": self.dragons.pk})
        self.assertEqual(Review.objects.get().review, "Edited")


class BooklistTests(BaseCase):
    def test_add_then_remove(self):
        self.client.force_login(self.ravi)
        url, data = reverse("books:user_booklist_update"), {"book_id": self.dragons.pk}
        self.client.post(url, data)
        self.assertEqual(list(Booklist.objects.get(user=self.ravi).books.all()), [self.dragons])
        self.client.post(url, data)
        self.assertFalse(Booklist.objects.get(user=self.ravi).books.exists())


class RecommendationTests(BaseCase):
    def titles(self, user=None):
        if user:
            self.client.force_login(user)
        response = self.client.get(reverse("books:recommendation"))
        return [b.title for b in response.context["sorted_recomended_books"]]

    def test_same_genre_comes_first_even_when_rated_lower(self):
        Booklist.objects.create(user=self.ravi).books.add(self.dragons)
        Rating.objects.rate(self.empires, 5, user=self.asha)
        Rating.objects.rate(self.wizards, 3, user=self.asha)
        self.assertEqual(self.titles(self.ravi), ["Wizards", "Empires"])

    def test_books_you_know_are_not_recommended(self):
        Booklist.objects.create(user=self.ravi).books.add(self.dragons)
        Rating.objects.rate(self.wizards, 5, user=self.ravi)
        self.add_book("Mine", self.ravi, self.fantasy)
        self.assertEqual(self.titles(self.ravi), ["Empires"])

    def test_visitors_see_highest_rated_first(self):
        Rating.objects.rate(self.empires, 5, user=self.asha)
        Rating.objects.rate(self.dragons, 2, user=self.asha)
        self.assertEqual(self.titles()[:2], ["Empires", "Dragons"])


class AccountTests(BaseCase):
    def test_sign_up_logs_in(self):
        response = self.client.post(reverse("accounts:create_account"),
                                    {"email": "new@example.com", "password": PASSWORD})
        self.assertRedirects(response, reverse("accounts:user_profile"))

    def test_weak_password_is_rejected(self):
        self.client.post(reverse("accounts:create_account"),
                         {"email": "new@example.com", "password": "123"})
        self.assertFalse(User.objects.filter(email="new@example.com").exists())

    def test_password_reset_sends_an_email(self):
        self.client.post(reverse("password_reset"), {"email": "asha@example.com"})
        self.assertEqual([m.to for m in mail.outbox], [["asha@example.com"]])

    def test_password_reset_can_be_finished(self):
        self.client.post(reverse("password_reset"), {"email": "asha@example.com"})
        link = re.search(r"/password-reset-confirm/\S+", mail.outbox[0].body).group()
        page = self.client.get(link, follow=True)
        self.assertContains(page, 'name="new_password1"')
        new = "another-long-passphrase-77"
        done = self.client.post(page.request["PATH_INFO"],
                                {"new_password1": new, "new_password2": new}, follow=True)
        self.assertEqual(done.status_code, 200)
        self.assertTrue(self.client.login(username="asha@example.com", password=new))
        self.assertContains(self.client.get(link, follow=True), "expired")

    def test_changing_or_resetting_a_password_revokes_the_api_token(self):
        new = "another-long-passphrase-77"
        Token.objects.create(user=self.asha)
        Token.objects.create(user=self.ravi)
        self.client.force_login(self.asha)
        self.client.post(reverse("accounts:change_password"), {
            "old_password": PASSWORD, "new_password1": new, "new_password2": new})
        self.assertFalse(Token.objects.filter(user=self.asha).exists())
        self.assertTrue(Token.objects.filter(user=self.ravi).exists())

        Token.objects.create(user=self.asha)
        self.client.logout()
        self.client.post(reverse("password_reset"), {"email": "asha@example.com"})
        link = re.search(r"/password-reset-confirm/\S+", mail.outbox[0].body).group()
        page = self.client.get(link, follow=True)
        self.client.post(page.request["PATH_INFO"], {"new_password1": PASSWORD, "new_password2": PASSWORD})
        self.assertFalse(Token.objects.filter(user=self.asha).exists())

    def test_logging_in_or_editing_a_profile_keeps_the_api_token(self):
        Token.objects.create(user=self.asha)
        self.client.post(reverse("accounts:login"), {"username": "asha@example.com", "password": PASSWORD})
        self.client.post(reverse("accounts:update_account"), {"email": "asha@example.com", "name": "Asha K"})
        self.asha.refresh_from_db()
        self.assertEqual(self.asha.name, "Asha K")
        self.assertTrue(Token.objects.filter(user=self.asha).exists())

    def test_password_is_hidden_while_typing(self):
        page = self.client.get(reverse("accounts:create_account"))
        self.assertContains(page, '<input type="password" name="password"')

    def test_only_admins_can_open_the_admin(self):
        self.client.force_login(self.ravi)
        self.assertEqual(self.client.get("/admin/").status_code, 302)
        self.client.force_login(User.objects.create_superuser("boss@example.com", PASSWORD))
        self.assertEqual(self.client.get("/admin/").status_code, 200)
        self.assertEqual(self.client.get("/admin/accounts/user/").status_code, 200)
