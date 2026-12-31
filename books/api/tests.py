from django.urls import reverse
from rest_framework.test import APIClient

from books.models import Book, Booklist
from books.tests import PASSWORD, BaseCase


class ApiTests(BaseCase):
    def setUp(self):
        self.client = APIClient()
        self.detail = reverse("api-books:book-detail", args=[self.dragons.slug])

    def log_in(self, email):
        response = self.client.post(reverse("api-token"), {"username": email, "password": PASSWORD})
        self.client.credentials(HTTP_AUTHORIZATION="Token " + response.data["token"])

    def test_anyone_can_list_and_search(self):
        url = reverse("api-books:book-list")
        self.assertEqual(self.client.get(url).data["count"], 3)
        self.assertEqual(self.client.get(url, {"q": "dragon"}).data["count"], 1)

    def test_no_private_user_data_is_exposed(self):
        body = self.client.get(self.detail).content.decode()
        self.assertNotIn("asha@example.com", body)
        self.assertNotIn("password", body)

    def test_create_needs_a_token_and_sets_the_owner(self):
        url, data = reverse("api-books:book-list"), {"title": "From API", "genres": ["Fantasy"]}
        self.assertEqual(self.client.post(url, data, format="json").status_code, 401)
        self.log_in("ravi@example.com")
        self.assertEqual(self.client.post(url, data, format="json").status_code, 201)
        self.assertEqual(Book.objects.get(title="From API").user, self.ravi)

    def test_only_the_owner_can_change_or_delete(self):
        self.log_in("ravi@example.com")
        self.assertEqual(self.client.patch(self.detail, {"title": "X"}).status_code, 403)
        self.assertEqual(self.client.delete(self.detail).status_code, 403)
        self.log_in("asha@example.com")
        self.assertEqual(self.client.patch(self.detail, {"title": "X"}).status_code, 200)

    def test_booklist_and_recommendations(self):
        self.assertEqual(self.client.get(reverse("api-books:booklist")).status_code, 401)
        Booklist.objects.create(user=self.ravi).books.add(self.dragons)
        self.log_in("ravi@example.com")
        saved = self.client.get(reverse("api-books:booklist")).data["results"]
        self.assertEqual([b["title"] for b in saved], ["Dragons"])
        ideas = self.client.get(reverse("api-books:recommendations")).data
        self.assertEqual(ideas[0]["title"], "Wizards")
