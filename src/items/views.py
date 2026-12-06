import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from claims.forms import ClaimForm

from .forms import ItemForm
from .models import Item
from .services import find_matches, report_item

PAGE_SIZE = 20

logger = logging.getLogger("lostandfound.items")


def _filtered_items(params):
    items = Item.objects.order_by("-occurred_at")
    q = params.get("q", "").strip()
    if q:
        items = items.filter(Q(title__icontains=q) | Q(description__icontains=q))
    for field, choices in (
        ("kind", Item.Kind.values),
        ("category", Item.Category.values),
        ("building", Item.Building.values),
        ("status", Item.Status.values),
    ):
        value = params.get(field, "")
        if value in choices:
            items = items.filter(**{field: value})
    date_from = parse_date(params.get("date_from", "") or "")
    if date_from:
        items = items.filter(occurred_at__date__gte=date_from)
    date_to = parse_date(params.get("date_to", "") or "")
    if date_to:
        items = items.filter(occurred_at__date__lte=date_to)
    if params.get("at_security") == "1":
        items = items.filter(held_by_security=True)
    return items


def item_list(request):
    try:
        items = _filtered_items(request.GET)
        page = Paginator(items, PAGE_SIZE).get_page(request.GET.get("page"))
    except ValueError:  # malformed date such as 2026-13-40
        messages.error(request, "Invalid date filter.")
        return redirect("item_list")
    query = request.GET.copy()
    query.pop("page", None)
    return render(
        request,
        "items/list.html",
        {
            "page": page,
            "kinds": Item.Kind.choices,
            "categories": Item.Category.choices,
            "buildings": Item.Building.choices,
            "statuses": Item.Status.choices,
            "filters": request.GET,
            "query": query.urlencode(),
        },
    )


def item_detail(request, item_id):
    item = get_object_or_404(Item, pk=item_id)
    user = request.user
    is_security = user.is_authenticated and user.is_staff
    claims = item.claims.select_related("claimant").order_by("-created_at")
    if not is_security:
        # Claims are reviewed by security; a user only sees their own.
        claims = claims.filter(claimant_id=user.id) if user.is_authenticated else claims.none()
    is_owner = user.is_authenticated and user.id == item.reporter_id
    can_claim = (
        user.is_authenticated
        and item.kind == Item.Kind.FOUND
        and item.status == Item.Status.AVAILABLE
        and not is_owner
        and not item.claims.filter(claimant_id=user.id).exists()
    )
    show_matches = is_owner and item.kind == Item.Kind.LOST and item.status == Item.Status.AVAILABLE
    return render(
        request,
        "items/detail.html",
        {
            "item": item,
            "claims": claims,
            "is_security": is_security,
            "is_owner": is_owner,
            "can_claim": can_claim,
            "claim_form": ClaimForm(),
            "matches": find_matches(item) if show_matches else None,
        },
    )


@login_required
def report_item_view(request):
    form = ItemForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        item = report_item(reporter=request.user, **form.cleaned_data)
        logger.info("item.created item=%s kind=%s", item.pk, item.kind)
        if item.kind == Item.Kind.LOST:
            count = find_matches(item).count()
            messages.success(
                request,
                f"Lost item posted. We found {count} possible match{'es' if count != 1 else ''} below."
                if count else "Lost item posted. No matching found items yet.",
            )
        else:
            messages.success(request, f"Found item #{item.id} reported.")
        return redirect("item_detail", item_id=item.id)
    return render(request, "items/report.html", {"form": form})


@login_required
@require_POST
def toggle_security_view(request, item_id):
    """Security staff record whether a found item is kept at the security desk."""
    if not request.user.is_staff:
        raise PermissionDenied
    item = get_object_or_404(Item, pk=item_id, kind=Item.Kind.FOUND)
    item.held_by_security = not item.held_by_security
    item.save(update_fields=["held_by_security"])
    messages.success(
        request,
        "Marked as kept at security." if item.held_by_security else "Marked as not at security.",
    )
    return redirect("item_detail", item_id=item.id)


def _item_json(item, request):
    # No reporter details: FR-5 forbids exposing the finder's personal data.
    return {
        "id": item.id,
        "kind": item.kind,
        "category": item.category,
        "title": item.title,
        "description": item.description,
        "building": item.building,
        "location": item.found_location,
        "occurred_at": item.occurred_at.isoformat(),
        "status": item.status,
        "held_by_security": item.held_by_security,
        "photo_urls": [request.build_absolute_uri(p.url) for p in item.photos],
        "created_at": item.created_at.isoformat(),
    }


def item_list_api(request):
    """GET: list with the same filters as the HTML page. POST: create an item (201)."""
    if request.method == "POST":
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Sign in required."}, status=401)
        form = ItemForm(request.POST, request.FILES)
        if not form.is_valid():
            return JsonResponse({"errors": form.errors}, status=400)
        item = report_item(reporter=request.user, **form.cleaned_data)
        logger.info("item.created item=%s kind=%s via=api", item.pk, item.kind)
        return JsonResponse(_item_json(item, request), status=201)

    try:
        page = Paginator(_filtered_items(request.GET), PAGE_SIZE).get_page(request.GET.get("page"))
    except ValueError:
        return JsonResponse({"error": "Invalid date filter."}, status=400)
    return JsonResponse(
        {
            "count": page.paginator.count,
            "page": page.number,
            "num_pages": page.paginator.num_pages,
            "results": [_item_json(item, request) for item in page],
        }
    )


def item_detail_api(request, item_id):
    item = get_object_or_404(Item, pk=item_id)
    return JsonResponse(_item_json(item, request))
