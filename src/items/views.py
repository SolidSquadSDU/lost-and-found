from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from claims.forms import ClaimForm

from .forms import ItemForm
from .models import Item
from .services import report_item

PAGE_SIZE = 20


def _filtered_items(params):
    items = Item.objects.select_related("reporter").order_by("-created_at")
    q = params.get("q", "").strip()
    if q:
        items = items.filter(Q(title__icontains=q) | Q(description__icontains=q))
    location = params.get("location", "").strip()
    if location:
        items = items.filter(found_location__icontains=location)
    status = params.get("status", "")
    if status in Item.Status.values:
        items = items.filter(status=status)
    return items


def item_list(request):
    page = Paginator(_filtered_items(request.GET), PAGE_SIZE).get_page(request.GET.get("page"))
    query = request.GET.copy()
    query.pop("page", None)
    return render(
        request,
        "items/list.html",
        {
            "page": page,
            "statuses": Item.Status.choices,
            "filters": request.GET,
            "query": query.urlencode(),
        },
    )


def item_detail(request, item_id):
    item = get_object_or_404(Item.objects.select_related("reporter"), pk=item_id)
    claims = item.claims.select_related("claimant").order_by("-created_at")
    user = request.user
    is_reviewer = user.is_authenticated and (user.is_staff or user.id == item.reporter_id)
    already_claimed = user.is_authenticated and claims.filter(claimant=user).exists()
    return render(
        request,
        "items/detail.html",
        {
            "item": item,
            # Claim details are private to the reporter/staff; claimants see their own.
            "claims": claims if is_reviewer else claims.filter(claimant_id=user.id or 0),
            "is_reviewer": is_reviewer,
            "already_claimed": already_claimed,
            "claim_form": ClaimForm(),
        },
    )


@login_required
def report_item_view(request):
    form = ItemForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        item = report_item(reporter=request.user, **form.cleaned_data)
        messages.success(request, f"Reported item #{item.id}.")
        return redirect("item_detail", item_id=item.id)
    return render(request, "items/report.html", {"form": form})


def _item_json(item, request):
    return {
        "id": item.id,
        "title": item.title,
        "description": item.description,
        "found_location": item.found_location,
        "status": item.status,
        "photo_url": request.build_absolute_uri(item.photo.url) if item.photo else None,
        "reporter": item.reporter.username,
        "created_at": item.created_at.isoformat(),
    }


def item_list_api(request):
    """Read-only JSON for mobile clients. Same filters as the HTML list."""
    page = Paginator(_filtered_items(request.GET), PAGE_SIZE).get_page(request.GET.get("page"))
    return JsonResponse(
        {
            "count": page.paginator.count,
            "page": page.number,
            "num_pages": page.paginator.num_pages,
            "results": [_item_json(item, request) for item in page],
        }
    )


def item_detail_api(request, item_id):
    item = get_object_or_404(Item.objects.select_related("reporter"), pk=item_id)
    return JsonResponse(_item_json(item, request))
