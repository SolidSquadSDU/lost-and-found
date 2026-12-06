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
        self.security = User.objects.create_user("security", password="pass", is_staff=True)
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

    def test_finder_cannot_approve_only_security(self):
        claim = create_claim(item=self.item, claimant=self.claimant, reason="mine")
        self.client.force_login(self.reporter)
        self.assertEqual(self.client.post(reverse("approve_claim", args=[claim.id])).status_code, 403)

    def test_handover_records_collection_time(self):
        claim = create_claim(item=self.item, claimant=self.claimant, reason="mine")
        self.client.force_login(self.security)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("approve_claim", args=[claim.id]))
        self.client.post(reverse("complete_handover", args=[claim.id]))
        claim.refresh_from_db()
        self.item.refresh_from_db()
        self.assertEqual(claim.status, Claim.Status.HANDED_OVER)
        self.assertIsNotNone(claim.collected_at)
        self.assertEqual(self.item.status, Item.Status.RETURNED)
        self.assertEqual(HandoverTask.objects.get().status, HandoverTask.Status.COMPLETED)

    def test_cannot_hand_over_pending_claim(self):
        claim = create_claim(item=self.item, claimant=self.claimant, reason="mine")
        self.client.force_login(self.security)
        self.client.post(reverse("complete_handover", args=[claim.id]))
        claim.refresh_from_db()
        self.assertEqual(claim.status, Claim.Status.PENDING)

    def test_claim_needs_proof_text_or_file(self):
        self.claim_as(self.claimant, {"reason": "It is definitely mine", "confirm": "on"})
        self.assertFalse(Claim.objects.exists())

    def test_proof_file_is_private(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        proof = SimpleUploadedFile("receipt.pdf", b"%PDF-1.4 test", content_type="application/pdf")
        self.claim_as(self.claimant, {"reason": "It is definitely mine", "proof_file": proof, "confirm": "on"})
        claim = Claim.objects.get()
        url = reverse("claim_proof", args=[claim.id])
        self.client.force_login(self.reporter)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(self.security)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b"".join(response.streaming_content), b"%PDF-1.4 test")
        claim.proof_file.delete(save=False)

    def test_lost_item_cannot_be_claimed(self):
        lost = report_item(reporter=self.other, title="Phone", description="d", found_location="x", kind=Item.Kind.LOST)
        self.client.force_login(self.claimant)
        self.client.post(reverse("create_claim", args=[lost.id]), VALID)
        self.assertFalse(Claim.objects.filter(item=lost).exists())

    def test_claim_detail_is_private(self):
        claim = create_claim(item=self.item, claimant=self.claimant, reason="mine")
        url = reverse("claim_detail", args=[claim.id])
        for outsider in (self.other, self.reporter):
            self.client.force_login(outsider)
            self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(self.claimant)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_review_page_is_for_security_only(self):
        create_claim(item=self.item, claimant=self.claimant, reason="mine")
        self.client.force_login(self.reporter)
        self.assertEqual(self.client.get(reverse("pending_claims")).status_code, 403)
        self.client.force_login(self.security)
        self.assertContains(self.client.get(reverse("pending_claims")), "Bag")
