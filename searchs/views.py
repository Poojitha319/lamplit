from itertools import chain
from django.views import generic

from accounts.models import User
from pages.models import NewsAndEvent
from books.models import Book


class SearchView(generic.ListView):
    template_name = 'searchs/search_view.html'
    paginate_by = 20
    count = 0
    
    def get_context_data(self, *args, **kwargs):
        context = super().get_context_data(*args, **kwargs)
        context['count'] = self.count or 0
        context['query'] = self.request.GET.get('q')
        return context

    def get_queryset(self):
        request = self.request
        query = request.GET.get("q")
        
        if query is not None:
            qs = list(chain(
                Book.objects.search(query).prefetch_related("genres"),
                User.objects.search(query),
                NewsAndEvent.objects.search(query),
            ))
            self.count = len(qs)
            return qs
        return NewsAndEvent.objects.none() # just an empty queryset as default
