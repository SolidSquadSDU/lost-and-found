from .models import Item


def report_item(*, reporter, title, description, found_location, photo=None):
    """Store a newly reported found item as AVAILABLE."""
    return Item.objects.create(
        reporter=reporter,
        title=title,
        description=description,
        found_location=found_location,
        photo=photo or "",
        status=Item.Status.AVAILABLE,
    )
