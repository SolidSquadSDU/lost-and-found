from django.urls import path

from . import views

urlpatterns = [
    path("", views.outbox_view, name="notification_outbox"),
    path("send/", views.send_pending_view, name="send_notifications"),
]
