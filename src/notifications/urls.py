from django.urls import path

from . import views

urlpatterns = [
    path("", views.outbox_view, name="notification_outbox"),
    path("inbox/", views.inbox_view, name="inbox"),
    path("send/", views.send_pending_view, name="send_notifications"),
]
