from django.urls import path

from . import views

urlpatterns = [
    path("authorize/", views.authorize_view, name="fake_sso_authorize"),
]
