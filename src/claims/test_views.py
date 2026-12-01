from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from items.models import Item
from items.services import report_item

from .models import Claim, HandoverTask
from .services import approve_claim, create_claim
from .states import ClaimTransitionError

User = get_user_model()
VALID = {"reason": "My laptop stickers are on it", "proof_details": "Blue keychain inside", "confirm": "on"}


class ClaimFlowViewTests(TestCase):
    def setUp(self):
        self.reporter = User.objects.create_user("reporter", password="pass")
        self.claimant = User.objects.create_user("claimant", password="pass")
        self.other = User.objects.create_user("other", password="pass")
        self.item = report_item(
            reporter=self.reporter, title="Bag", description="Black bag", found_location="Gym"
        )

    def claim_as(self, user, data=VALID):
        self.client.force_login(user)
        return self.client.post(reverse("create_claim", args=[self.item.id]), data)

    def test_stranger_cannot_approve(self):
        claim = create_claim(item=self.item, claimant=self.claimant, reason="mine")
        self.client.force_login(self.other)
        response = self.client.post(reverse("approve_claim", args=[claim.id]))
        self.assertEqual(response.status_code, 403)
        claim.refresh_from_db()
        self.assertEqual(claim.status, Claim.Status.PENDING)

    def test_short_reason_is_rejected(self):
        self.claim_as(self.claimant, {"reason": "mine", "proof_details": "x" * 20, "confirm": "on"})
        self.assertFalse(Claim.objects.exists())

    def test_duplicate_claim_shows_error_not_500(self):
        self.claim_as(self.claimant)
        response = self.claim_as(self.claimant)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Claim.objects.count(), 1)

    def test_approving_one_claim_rejects_others_and_blocks_second_approve(self):
        first = create_claim(item=self.item, claimant=self.claimant, reason="mine")
        second = create_claim(item=self.item, claimant=self.other, reason="mine too")
        approve_claim(first)
        second.refresh_from_db()
        self.assertEqual(second.status, Claim.Status.REJECTED)
        with self.assertRaises(ClaimTransitionError):
            approve_claim(second)

    def test_handover_marks_item_returned(self):
        claim = create_claim(item=self.item, claimant=self.claimant, reason="mine")
        self.client.force_login(self.reporter)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("approve_claim", args=[claim.id]))
        self.client.post(reverse("complete_handover", args=[claim.id]))
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, Item.Status.RETURNED)
        self.assertEqual(HandoverTask.objects.get().status, HandoverTask.Status.COMPLETED)

    def test_claim_detail_is_private(self):
        claim = create_claim(item=self.item, claimant=self.claimant, reason="mine")
        url = reverse("claim_detail", args=[claim.id])
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(self.claimant)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_pending_page_shows_only_own_items(self):
        create_claim(item=self.item, claimant=self.claimant, reason="mine")
        self.client.force_login(self.other)
        self.assertContains(self.client.get(reverse("pending_claims")), "No pending claims")
        self.client.force_login(self.reporter)
        self.assertContains(self.client.get(reverse("pending_claims")), "Bag")
