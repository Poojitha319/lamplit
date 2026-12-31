from django.contrib import messages
from django.urls import reverse_lazy
from django.views import generic

from books.models import Review

from .forms import ContactForm
from .models import Contact, NewsAndEvent


class HomeView(generic.TemplateView):
    template_name = "pages/index.html"

    def get_context_data(self, **kwargs):
        reviews = Review.objects.select_related("user", "book").order_by("-timestamp")
        return super().get_context_data(latest_reviews=reviews[:3], **kwargs)


class ContactCreateView(generic.CreateView):
    model = Contact
    form_class = ContactForm
    template_name = "pages/contact.html"
    success_url = reverse_lazy("pages:contact")

    def form_valid(self, form):
        messages.success(self.request, "Thank you for the message! We will be in touch very soon.")
        return super().form_valid(form)


class NewsAndEventList(generic.ListView):
    model = NewsAndEvent
    context_object_name = 'items'
    template_name='pages/newsandevent_list.html'
