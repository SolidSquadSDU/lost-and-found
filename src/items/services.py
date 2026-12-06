from .models import Item

PHOTO_FIELDS = ("photo", "photo2", "photo3")


def report_item(*, reporter, title, description, found_location, **extra):
    """Store a new lost or found item post as AVAILABLE (active)."""
    for name in PHOTO_FIELDS:
        extra[name] = extra.get(name) or ""  # empty upload -> no file
    return Item.objects.create(
        reporter=reporter,
        title=title,
        description=description,
        found_location=found_location,
        status=Item.Status.AVAILABLE,
        **extra,
    )


def find_matches(lost_item):
    """Active found items whose title contains the lost item's full title (case-insensitive)."""
    return Item.objects.filter(
        kind=Item.Kind.FOUND,
        status=Item.Status.AVAILABLE,
        title__icontains=lost_item.title.strip(),
    ).order_by("-occurred_at")
