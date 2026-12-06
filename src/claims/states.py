"""
State pattern for claim lifecycle.

Problem: approve/reject behavior depends on the current claim status.
Participants: ClaimState, PendingState, ApprovedState, RejectedState, HandedOverState,
get_claim_state.
"""

from django.utils import timezone

from items.models import Item


class ClaimTransitionError(Exception):
    """Raised when a claim status transition is not allowed."""


# State pattern: shared interface for claim lifecycle stages
class ClaimState:
    def approve(self, claim):
        raise ClaimTransitionError(
            f"Cannot approve a claim in status {claim.status}."
        )

    def reject(self, claim):
        raise ClaimTransitionError(
            f"Cannot reject a claim in status {claim.status}."
        )

    def hand_over(self, claim):
        raise ClaimTransitionError(
            f"Cannot hand over a claim in status {claim.status}."
        )


class PendingState(ClaimState):
    # State pattern: Pending → Approved
    def approve(self, claim):
        # Another claim on this item may already have been approved.
        if claim.item.status != Item.Status.AVAILABLE:
            raise ClaimTransitionError(
                f"Item is already {claim.item.status.lower()}; cannot approve another claim."
            )
        claim.status = claim.Status.APPROVED
        claim.save(update_fields=["status"])
        claim.item.status = Item.Status.CLAIMED
        claim.item.save(update_fields=["status"])
        return claim

    # State pattern: Pending → Rejected
    def reject(self, claim):
        claim.status = claim.Status.REJECTED
        claim.save(update_fields=["status"])
        return claim


class ApprovedState(ClaimState):
    # State pattern: Approved → Handed over (owner collected the item)
    def hand_over(self, claim):
        claim.status = claim.Status.HANDED_OVER
        claim.collected_at = timezone.now()
        claim.save(update_fields=["status", "collected_at"])
        claim.item.status = Item.Status.RETURNED
        claim.item.save(update_fields=["status"])
        return claim


class RejectedState(ClaimState):
    pass


class HandedOverState(ClaimState):
    pass


def get_claim_state(claim):
    # State pattern: pick behavior from current claim.status
    states = {
        claim.Status.PENDING: PendingState(),
        claim.Status.APPROVED: ApprovedState(),
        claim.Status.REJECTED: RejectedState(),
        claim.Status.HANDED_OVER: HandedOverState(),
    }
    return states[claim.status]
