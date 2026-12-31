from django.contrib import messages
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import redirect, render
from django.views import generic

from books.models import Book, Booklist

from .forms import UserCreateForm, UserUpdateForm
from .models import User


class CreateUserView(generic.FormView):
    form_class = UserCreateForm
    template_name = "accounts/user_form.html"
    success_url = "/accounts/profile/"

    def form_valid(self, form):
        login(self.request, form.save())
        return super().form_valid(form)


@login_required
def profile_page(request):
    user_books = Book.objects.filter(user=request.user)
    booklist_obj = Booklist.objects.for_user(request.user)
    return render(
        request,
        "accounts/user_profile.html",
        {"user_books": user_books, "book_list_obj": booklist_obj},
    )


class UserDetailView(generic.DetailView):
    model = User
    template_name = "accounts/user_detail.html"

    def get_context_data(self, **kwargs):
        context = super(UserDetailView, self).get_context_data(**kwargs)
        book_list_obj = Booklist.objects.filter(user=self.object).first()
        context["detail_user_booklist"] = book_list_obj
        context["detail_user_books"] = Book.objects.filter(user=self.object)
        return context


@login_required
def user_update(request):
    if request.method == "POST":
        form = UserUpdateForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Account updated!")
            return redirect("accounts:user_profile")
        else:
            messages.error(request, "Please correct the error(s) below. ")
    else:
        form = UserUpdateForm(instance=request.user)
    return render(
        request,
        "accounts/user_setting.html",
        {
            "form": form,
        },
    )


@login_required
def change_password(request):
    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Password changed!")
            return redirect("accounts:user_profile")
        else:
            messages.error(request, "Please correct the error(s) below. ")
    else:
        form = PasswordChangeForm(request.user)
    return render(
        request,
        "accounts/password_change.html",
        {
            "form": form,
        },
    )
