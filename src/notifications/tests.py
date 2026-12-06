from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from claims.events import ClaimApproved
from claims.models import Claim
from claims.publishers import publish_claim_approved
from claims.services import approve_claim, create_claim, reject_claim
from items.services import report_item
from notifications.models import NotificationOutbox

User = get_user_model()


class NotificationOutboxTests(TestCase):

    def setUp(self):
        reporter = User.objects.create_user(username="reporter", password="pass")
        claimant = User.objects.create_user(username="claimant", password="pass")
        item = report_item(
            reporter=reporter,
            title="Wallet",
            description="Brown wallet",
            found_location="Hall",
        )
        self.claim = create_claim(item=item, claimant=claimant, reason="Mine")

    def has_event(self, event_type):
        return NotificationOutbox.objects.filter(
            claim=self.claim, event_type=event_type
        ).exists()

    def test_create_claim_writes_claim_created(self):
        self.assertTrue(self.has_event(NotificationOutbox.EventType.CLAIM_CREATED))

    def test_approve_claim_writes_claim_approved(self):
        # The consumer runs after commit, so run the on_commit callbacks.
        with self.captureOnCommitCallbacks(execute=True):
            approve_claim(self.claim)
        self.assertTrue(self.has_event(NotificationOutbox.EventType.CLAIM_APPROVED))

    def test_reject_claim_writes_claim_rejected(self):
        reject_claim(self.claim)
        self.assertTrue(self.has_event(NotificationOutbox.EventType.CLAIM_REJECTED))


class ApprovalNotificationConsumerTests(TestCase):

    def setUp(self):
        reporter = User.objects.create_user(username="reporter", password="pass")
        claimant = User.objects.create_user(username="claimant", password="pass")
        item = report_item(
            reporter=reporter,
            title="Wallet",
            description="Brown wallet",
            found_location="Hall",
        )
        self.claim = create_claim(item=item, claimant=claimant, reason="Mine")

    def approved_rows(self):
        return NotificationOutbox.objects.filter(
            claim=self.claim,
            event_type=NotificationOutbox.EventType.CLAIM_APPROVED,
        )

    def test_successful_reaction(self):
        with patch(
            "claims.services.publish_claim_approved",
            wraps=publish_claim_approved,
        ) as publisher:
            with self.captureOnCommitCallbacks(execute=True):
                approve_claim(self.claim)

        # 1. main operation succeeded
        self.claim.refresh_from_db()
        self.assertEqual(self.claim.status, Claim.Status.APPROVED)
        # 2. event was published
        publisher.assert_called_once()
        self.assertEqual(publisher.call_args.args[0].claim_id, self.claim.pk)
        # 3. consumer created a pending notification
        notification = self.approved_rows().get()
        self.assertEqual(notification.status, NotificationOutbox.Status.PENDING)

    def test_duplicate_delivery_creates_one_notification(self):
        event = ClaimApproved(
            event_id=uuid4(),
            occurred_at=timezone.now(),
            claim_id=self.claim.pk,
            item_id=self.claim.item_id,
            claimant_id=self.claim.claimant_id,
            reporter_id=self.claim.item.reporter_id,
        )

        publish_claim_approved(event)
        publish_claim_approved(event)

        self.assertEqual(self.approved_rows().count(), 1)


class DeliveryTests(TestCase):
    def test_deliver_pending_sends_email_and_marks_rows(self):
        from django.core import mail

        from notifications.services import deliver_pending

        reporter = User.objects.create_user(username="r", email="r@campus.local")
        claimant = User.objects.create_user(username="c")  # no email -> FAILED
        item = report_item(reporter=reporter, title="Wallet", description="d", found_location="Hall")
        claim = create_claim(item=item, claimant=claimant, reason="Mine")
        reject_claim(claim)

        self.assertEqual(deliver_pending(), (1, 1))
        self.assertEqual(mail.outbox[0].to, ["r@campus.local"])
        rows = NotificationOutbox.objects.filter(claim=claim)
        self.assertFalse(rows.filter(status=NotificationOutbox.Status.PENDING).exists())
        self.assertTrue(all(r.processed_at for r in rows))


class InboxTests(TestCase):
    def test_inbox_shows_only_letters_for_user(self):
        from django.urls import reverse

        reporter = User.objects.create_user(username="r", password="p")
        claimant = User.objects.create_user(username="c", password="p")
        item = report_item(reporter=reporter, title="Wallet", description="d", found_location="Hall")
        claim = create_claim(item=item, claimant=claimant, reason="Mine")
        reject_claim(claim)

        self.client.force_login(reporter)
        response = self.client.get(reverse("inbox"))
        self.assertContains(response, "New claim on Wallet")
        self.assertNotContains(response, "rejected")

        self.client.force_login(claimant)
        response = self.client.get(reverse("inbox"))
        self.assertContains(response, "Your claim was rejected")
        self.assertNotContains(response, "New claim")


class WorkerRetryTests(TestCase):
    def test_provider_outage_keeps_row_pending_then_sends(self):
        from notifications.services import MAX_ATTEMPTS, deliver_pending

        reporter = User.objects.create_user(username="r", email="r@campus.local")
        claimant = User.objects.create_user(username="c", email="c@campus.local")
        item = report_item(reporter=reporter, title="Wallet", description="d", found_location="Hall")
        create_claim(item=item, claimant=claimant, reason="Mine")  # reporting works during outage
        row = NotificationOutbox.objects.get()

        with patch("notifications.services.send_mail", side_effect=ConnectionError("SMTP down")):
            deliver_pending()
        row.refresh_from_db()
        self.assertEqual(row.status, NotificationOutbox.Status.PENDING)
        self.assertEqual(row.attempts, 1)
        self.assertIn("SMTP down", row.last_error)

        deliver_pending()  # provider is back
        row.refresh_from_db()
        self.assertEqual(row.status, NotificationOutbox.Status.SENT)

    def test_gives_up_after_max_attempts(self):
        from notifications.services import MAX_ATTEMPTS, deliver_pending

        reporter = User.objects.create_user(username="r", email="r@campus.local")
        claimant = User.objects.create_user(username="c")
        item = report_item(reporter=reporter, title="Wallet", description="d", found_location="Hall")
        create_claim(item=item, claimant=claimant, reason="Mine")
        with patch("notifications.services.send_mail", side_effect=ConnectionError("down")):
            for _ in range(MAX_ATTEMPTS):
                deliver_pending()
        self.assertEqual(NotificationOutbox.objects.get().status, NotificationOutbox.Status.FAILED)
