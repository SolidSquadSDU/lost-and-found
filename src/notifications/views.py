from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .models import NotificationOutbox
from .services import compose, deliver_pending, inbox_for


@staff_member_required
def outbox_view(request):
    status = request.GET.get("status", NotificationOutbox.Status.PENDING)
    rows = NotificationOutbox.objects.select_related("claim__item").order_by("-created_at")
    if status in NotificationOutbox.Status.values:
        rows = rows.filter(status=status)
    return render(
        request,
        "notifications/outbox.html",
        {"rows": rows[:200], "status": status, "statuses": NotificationOutbox.Status.choices},
    )


@staff_member_required
@require_POST
def send_pending_view(request):
    sent, failed = deliver_pending()
    messages.success(request, f"Sent: {sent}, failed: {failed}")
    return redirect("notification_outbox")


@login_required
def inbox_view(request):
    """Mock email inbox: shows the letters this user would get, no real mail needed."""
    letters = [(row, *compose(row)) for row in inbox_for(request.user)]
    return render(request, "notifications/inbox.html", {"letters": letters})
