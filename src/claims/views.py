from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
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


def _get_reviewable_claim(request, claim_id):
    claim = get_object_or_404(Claim.objects.select_related("item"), pk=claim_id)
    if not can_review_claim(request.user, claim):
        raise PermissionDenied("Only the item reporter or staff can do this.")
    return claim


@login_required
@require_POST
def create_claim_view(request, item_id):
    item = get_object_or_404(Item, pk=item_id)
    form = ClaimForm(request.POST)
    if not form.is_valid():
        for field, errors in form.errors.items():
            label = form.fields[field].label if field in form.fields else field
            messages.error(request, f"{label}: {' '.join(errors)}")
        return redirect("item_detail", item_id=item.id)

    try:
        claim = create_claim(
            item=item,
            claimant=request.user,
            reason=form.cleaned_data["reason"],
            proof_details=form.cleaned_data["proof_details"],
        )
        messages.success(request, f"Claim #{claim.id} submitted.")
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
        messages.success(request, f"Claim #{claim.id} approved.")
    except ClaimTransitionError as exc:
        messages.error(request, str(exc))
    return redirect("claim_detail", claim_id=claim.id)


@login_required
@require_POST
def reject_claim_view(request, claim_id):
    claim = _get_reviewable_claim(request, claim_id)
    try:
        reject_claim(claim)
        messages.success(request, f"Claim #{claim.id} rejected.")
    except ClaimTransitionError as exc:
        messages.error(request, str(exc))
    return redirect("claim_detail", claim_id=claim.id)


@login_required
@require_POST
def complete_handover_view(request, claim_id):
    claim = _get_reviewable_claim(request, claim_id)
    task = get_object_or_404(HandoverTask, claim=claim)
    try:
        complete_handover(task)
        messages.success(request, f"{claim.item.title} marked as returned.")
    except ClaimTransitionError as exc:
        messages.error(request, str(exc))
    return redirect("claim_detail", claim_id=claim.id)


@login_required
def claim_detail_view(request, claim_id):
    claim = get_object_or_404(
        Claim.objects.select_related("item", "item__reporter", "claimant"), pk=claim_id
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
def pending_claims_view(request):
    claims = Claim.objects.filter(status=Claim.Status.PENDING)
    if not request.user.is_staff:
        claims = claims.filter(item__reporter=request.user)
    claims = claims.select_related("item", "claimant", "item__reporter").order_by("-created_at")
    return render(request, "claims/pending.html", {"claims": claims})


@login_required
def my_claims_view(request):
    claims = (
        Claim.objects.filter(claimant=request.user)
        .select_related("item")
        .order_by("-created_at")
    )
    return render(request, "claims/mine.html", {"claims": claims})
