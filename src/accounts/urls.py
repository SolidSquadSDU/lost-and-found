from django.urls import path

from . import views

urlpatterns = [
    path("login/", views.sso_login_view, name="login"),
    path("callback/", views.sso_callback_view, name="sso_callback"),
]
