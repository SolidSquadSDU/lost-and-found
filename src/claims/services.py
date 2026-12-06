from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from items.models import Item
from notifications.models import NotificationOutbox

from .events import ClaimApproved
from .models import Claim, HandoverTask
from .publishers import publish_claim_approved
from .states import get_claim_state


def can_review_claim(user, claim):
    """Only campus security (staff) approves, rejects and hands over items."""
    return user.is_staff


def can_view_claim(user, claim):
    """Security and the claimant; the finder does not see who claimed (privacy)."""
    return can_review_claim(user, claim) or claim.claimant_id == user.id


@transaction.atomic
def create_claim(*, item, claimant, reason, proof_details="", proof_file=None):
    if item.kind != Item.Kind.FOUND:
        raise ValidationError("Only found items can be claimed.")
    if item.status != Item.Status.AVAILABLE:
        raise ValidationError("Only available items can be claimed.")
    if item.reporter_id == claimant.id:
        raise ValidationError("Reporter cannot claim their own item.")
    if Claim.objects.filter(item=item, claimant=claimant).exists():
        raise ValidationError("You have already claimed this item.")

    try:
        claim = Claim.objects.create(
            item=item,
            claimant=claimant,
            reason=reason,
            proof_details=proof_details,
            proof_file=proof_file or "",
            status=Claim.Status.PENDING,
        )
    except IntegrityError:  # concurrent duplicate submit
        raise ValidationError("You have already claimed this item.")
    NotificationOutbox.objects.create(
        claim=claim,
        event_type=NotificationOutbox.EventType.CLAIM_CREATED,
        status=NotificationOutbox.Status.PENDING,
    )
    return claim


@transaction.atomic
def approve_claim(claim):
    # Lock the item so two reviewers cannot approve two claims at once.
    claim.item = Item.objects.select_for_update().get(pk=claim.item_id)
    # State pattern: delegate approve to the current claim state
    claim = get_claim_state(claim).approve(claim)
    event = ClaimApproved(
        event_id=uuid4(),
        occurred_at=timezone.now(),
        claim_id=claim.pk,
        item_id=claim.item_id,
        claimant_id=claim.claimant_id,
        reporter_id=claim.item.reporter_id,
    )
    # The item is taken now, so the competing claims are rejected.
    for other in claim.item.claims.filter(status=Claim.Status.PENDING).exclude(pk=claim.pk):
        reject_claim(other)
    # Consumers see committed approval data; a rollback discards this callback.
    transaction.on_commit(lambda: publish_claim_approved(event))
    return claim


@transaction.atomic
def reject_claim(claim):
    # State pattern: delegate reject to the current claim state
    claim = get_claim_state(claim).reject(claim)
    NotificationOutbox.objects.create(
        claim=claim,
        event_type=NotificationOutbox.EventType.CLAIM_REJECTED,
        status=NotificationOutbox.Status.PENDING,
    )
    return claim


@transaction.atomic
def complete_handover(claim):
    """Security hands the item to its owner: claim HANDED_OVER, item RETURNED."""
    # State pattern: only an approved claim can be handed over
    claim = get_claim_state(claim).hand_over(claim)
    HandoverTask.objects.filter(claim=claim).update(status=HandoverTask.Status.COMPLETED)
    return claim
