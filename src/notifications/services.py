from django.core.mail import send_mail
from django.utils import timezone

from .models import NotificationOutbox

MESSAGES = {
    NotificationOutbox.EventType.CLAIM_CREATED: (
        "New claim on {item}",
        "{claimant} claimed \"{item}\". Review it: /claims/{claim}/",
    ),
    NotificationOutbox.EventType.CLAIM_APPROVED: (
        "Your claim was approved",
        "Your claim on \"{item}\" was approved. Bring your ID to collect it. /claims/{claim}/",
    ),
    NotificationOutbox.EventType.CLAIM_REJECTED: (
        "Your claim was rejected",
        "Your claim on \"{item}\" was rejected. /claims/{claim}/",
    ),
}


def recipient_for(notification):
    claim = notification.claim
    if notification.event_type == NotificationOutbox.EventType.CLAIM_CREATED:
        return claim.item.reporter
    return claim.claimant


def deliver(notification):
    """Send one outbox row by email and record SENT or FAILED."""
    claim = notification.claim
    user = recipient_for(notification)
    subject, body = MESSAGES[notification.event_type]
    context = {"item": claim.item.title, "claimant": claim.claimant.username, "claim": claim.pk}
    if not user.email:
        notification.status = NotificationOutbox.Status.FAILED
    else:
        try:
            send_mail(subject.format(**context), body.format(**context), None, [user.email])
            notification.status = NotificationOutbox.Status.SENT
        except Exception:
            notification.status = NotificationOutbox.Status.FAILED
    notification.processed_at = timezone.now()
    notification.save(update_fields=["status", "processed_at"])
    return notification


def deliver_pending():
    """Deliver every PENDING row. Returns (sent, failed)."""
    pending = NotificationOutbox.objects.filter(
        status=NotificationOutbox.Status.PENDING
    ).select_related("claim__item__reporter", "claim__claimant")
    results = [deliver(n).status for n in pending]
    return results.count(NotificationOutbox.Status.SENT), results.count(NotificationOutbox.Status.FAILED)
