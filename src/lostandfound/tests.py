from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from claims.services import create_claim
from items.services import report_item
from notifications.models import NotificationOutbox


class HealthCheckTests(TestCase):
    def test_ok_when_queue_is_fresh(self):
        data = self.client.get(reverse("health")).json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["notifications"]["pending"], 0)

    def test_degraded_when_notifications_stuck_over_15_minutes(self):
        User = get_user_model()
        reporter = User.objects.create_user("r")
        item = report_item(reporter=reporter, title="Wallet", description="d", found_location="Hall")
        create_claim(item=item, claimant=User.objects.create_user("c"), reason="Mine")
        NotificationOutbox.objects.update(created_at=timezone.now() - timedelta(minutes=20))

        data = self.client.get(reverse("health")).json()
        self.assertEqual(data["status"], "degraded")
        self.assertEqual(data["notifications"]["pending"], 1)
