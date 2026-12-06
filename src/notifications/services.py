import logging

from django.core.mail import send_mail
from django.db.models import Q
from django.utils import timezone

from .models import NotificationOutbox

MAX_ATTEMPTS = 5

logger = logging.getLogger("lostandfound.notifications")

MESSAGES = {
    NotificationOutbox.EventType.CLAIM_CREATED: (
        "New claim on {item}",
        "Someone claimed the item \"{item}\" you reported. Campus security will verify the claim.",
    ),
    NotificationOutbox.EventType.CLAIM_APPROVED: (
        "Your claim was approved",
        "Your claim on \"{item}\" was approved. Bring your ID to the campus security desk to collect it.",
    ),
    NotificationOutbox.EventType.CLAIM_REJECTED: (
        "Your claim was rejected",
        "Your claim on \"{item}\" was rejected.",
    ),
}


def recipient_for(notification):
    claim = notification.claim
    if notification.event_type == NotificationOutbox.EventType.CLAIM_CREATED:
        return claim.item.reporter
    return claim.claimant


def compose(notification):
    """Return (subject, body) of the email for one outbox row."""
    claim = notification.claim
    subject, body = MESSAGES[notification.event_type]
    context = {"item": claim.item.title, "claimant": claim.claimant.username, "claim": claim.pk}
    return subject.format(**context), body.format(**context)


def inbox_for(user):
    """Outbox rows addressed to this user — the mock mailbox shown on the site."""
    return (
        NotificationOutbox.objects.filter(
            Q(event_type=NotificationOutbox.EventType.CLAIM_CREATED, claim__item__reporter=user)
            | (~Q(event_type=NotificationOutbox.EventType.CLAIM_CREATED) & Q(claim__claimant=user))
        )
        .select_related("claim__item", "claim__claimant")
        .order_by("-created_at")
    )


def deliver(notification):
    """Send one outbox row by email and record the result.

    A provider error keeps the row PENDING so the worker retries it later;
    after MAX_ATTEMPTS it becomes FAILED. A user without email fails at once.
    """
    user = recipient_for(notification)
    subject, body = compose(notification)
    if not user.email:
        notification.status = NotificationOutbox.Status.FAILED
        notification.last_error = "Recipient has no email address."
        logger.error("notification.failed id=%s reason=no_email", notification.pk)
    else:
        notification.attempts += 1
        try:
            send_mail(subject, f"{body}\n\nOpen: /claims/{notification.claim_id}/", None, [user.email])
            notification.status = NotificationOutbox.Status.SENT
            notification.last_error = ""
            logger.info("notification.sent id=%s type=%s", notification.pk, notification.event_type)
        except Exception as exc:  # any provider failure must not break the queue
            notification.last_error = str(exc)[:255]
            if notification.attempts >= MAX_ATTEMPTS:
                notification.status = NotificationOutbox.Status.FAILED
                logger.error("notification.failed id=%s attempts=%s error=%s", notification.pk, notification.attempts, exc)
            else:
                logger.warning("notification.retry id=%s attempts=%s error=%s", notification.pk, notification.attempts, exc)
    if notification.status != NotificationOutbox.Status.PENDING:
        notification.processed_at = timezone.now()
    notification.save(update_fields=["status", "processed_at", "attempts", "last_error"])
    return notification


def deliver_pending():
    """Deliver every PENDING row. Returns (sent, failed)."""
    pending = NotificationOutbox.objects.filter(
        status=NotificationOutbox.Status.PENDING
    ).select_related("claim__item__reporter", "claim__claimant")
    results = [deliver(n).status for n in pending]
    return results.count(NotificationOutbox.Status.SENT), results.count(NotificationOutbox.Status.FAILED)


def queue_metrics():
    """Numbers for /health/: queue size, failures and age of the oldest waiting row."""
    from django.db.models import Min

    pending = NotificationOutbox.objects.filter(status=NotificationOutbox.Status.PENDING)
    oldest = pending.aggregate(oldest=Min("created_at"))["oldest"]
    return {
        "pending": pending.count(),
        "failed": NotificationOutbox.objects.filter(status=NotificationOutbox.Status.FAILED).count(),
        "oldest_pending_minutes": int((timezone.now() - oldest).total_seconds() // 60) if oldest else 0,
    }
