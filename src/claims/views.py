import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from items.models import Item

from .forms import ClaimForm
from .models import Claim, HandoverTask
from .services import (
    approve_claim,
    can_review_claim,
    can_view_claim,
    complete_handover,
    create_claim,
    reject_claim,
)
from .states import ClaimTransitionError

logger = logging.getLogger("lostandfound.claims")


def _get_reviewable_claim(request, claim_id):
    claim = get_object_or_404(Claim.objects.select_related("item"), pk=claim_id)
    if not can_review_claim(request.user, claim):
        logger.warning("claim.review_denied claim=%s user=%s", claim.pk, request.user.username)
        raise PermissionDenied("Only campus security can do this.")
    return claim


@login_required
@require_POST
def create_claim_view(request, item_id):
    item = get_object_or_404(Item, pk=item_id)
    form = ClaimForm(request.POST, request.FILES)
    if not form.is_valid():
        for field, errors in form.errors.items():
            label = form.fields[field].label if field in form.fields else "Claim"
            messages.error(request, f"{label}: {' '.join(errors)}")
        return redirect("item_detail", item_id=item.id)

    try:
        claim = create_claim(
            item=item,
            claimant=request.user,
            reason=form.cleaned_data["reason"],
            proof_details=form.cleaned_data["proof_details"],
            proof_file=form.cleaned_data["proof_file"],
        )
        logger.info("claim.created claim=%s item=%s", claim.pk, item.pk)
        messages.success(request, f"Claim #{claim.id} submitted. Campus security will review it.")
        return redirect("claim_detail", claim_id=claim.id)
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    return redirect("item_detail", item_id=item.id)


@login_required
@require_POST
def approve_claim_view(request, claim_id):
    claim = _get_reviewable_claim(request, claim_id)
    try:
        approve_claim(claim)
        logger.info("claim.approved claim=%s by=%s", claim.pk, request.user.username)
        messages.success(request, f"Claim #{claim.id} approved.")
    except ClaimTransitionError as exc:
        logger.warning("claim.transition_rejected claim=%s error=%s", claim.pk, exc)
        messages.error(request, str(exc))
    return redirect("claim_detail", claim_id=claim.id)


@login_required
@require_POST
def reject_claim_view(request, claim_id):
    claim = _get_reviewable_claim(request, claim_id)
    try:
        reject_claim(claim)
        logger.info("claim.rejected claim=%s by=%s", claim.pk, request.user.username)
        messages.success(request, f"Claim #{claim.id} rejected.")
    except ClaimTransitionError as exc:
        logger.warning("claim.transition_rejected claim=%s error=%s", claim.pk, exc)
        messages.error(request, str(exc))
    return redirect("claim_detail", claim_id=claim.id)


@login_required
@require_POST
def complete_handover_view(request, claim_id):
    claim = _get_reviewable_claim(request, claim_id)
    try:
        complete_handover(claim)
        logger.info("claim.handed_over claim=%s by=%s", claim.pk, request.user.username)
        messages.success(request, f"{claim.item.title} handed over to its owner.")
    except ClaimTransitionError as exc:
        logger.warning("claim.transition_rejected claim=%s error=%s", claim.pk, exc)
        messages.error(request, str(exc))
    return redirect("claim_detail", claim_id=claim.id)


@login_required
def claim_detail_view(request, claim_id):
    claim = get_object_or_404(
        Claim.objects.select_related("item", "claimant"), pk=claim_id
    )
    if not can_view_claim(request.user, claim):
        raise PermissionDenied
    return render(
        request,
        "claims/detail.html",
        {
            "claim": claim,
            "can_review": can_review_claim(request.user, claim),
            "notifications": claim.notifications.order_by("created_at"),
            "handover": HandoverTask.objects.filter(claim=claim).first(),
        },
    )


@login_required
def claim_proof_view(request, claim_id):
    """Serve the uploaded proof only to the claimant and security."""
    claim = get_object_or_404(Claim, pk=claim_id)
    if not can_view_claim(request.user, claim):
        raise PermissionDenied
    if not claim.proof_file:
        raise Http404
    return FileResponse(claim.proof_file.open("rb"), as_attachment=False)


@login_required
def pending_claims_view(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only campus security reviews claims.")
    claims = (
        Claim.objects.filter(status__in=[Claim.Status.PENDING, Claim.Status.APPROVED])
        .select_related("item", "claimant")
        .order_by("-status", "-created_at")  # PENDING before APPROVED
    )
    return render(request, "claims/pending.html", {"claims": claims})


@login_required
def my_claims_view(request):
    claims = (
        Claim.objects.filter(claimant=request.user)
        .select_related("item")
        .order_by("-created_at")
    )
    return render(request, "claims/mine.html", {"claims": claims})
