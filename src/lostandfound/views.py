from django import forms
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import redirect, render

from .forms import BootstrapFormMixin


class SignupForm(BootstrapFormMixin, UserCreationForm):
    email = forms.EmailField(required=True, help_text="Claim updates are sent here.")

    class Meta(UserCreationForm.Meta):
        fields = ("username", "email")


def signup_view(request):
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome, {user.username}!")
        return redirect("item_list")
    return render(request, "registration/signup.html", {"form": form})
