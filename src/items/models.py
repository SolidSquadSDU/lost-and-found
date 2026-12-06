from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils import timezone

PHOTO_EXTENSIONS = ["jpg", "jpeg", "png", "gif", "webp"]
MAX_PHOTOS = 3


def photo_field():
    # shortcut: extension check only (no Pillow); switch to ImageField if images must be verified.
    return models.FileField(
        upload_to="items/",
        blank=True,
        validators=[FileExtensionValidator(PHOTO_EXTENSIONS)],
    )


class Item(models.Model):

    class Kind(models.TextChoices):
        FOUND = "FOUND", "Found"
        LOST = "LOST", "Lost"

    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        CLAIMED = "CLAIMED", "Claimed"
        RETURNED = "RETURNED", "Returned"

    class Category(models.TextChoices):
        PHONE = "PHONE", "Phone"
        LAPTOP = "LAPTOP", "Laptop / tablet"
        ID_CARD = "ID_CARD", "ID card / documents"
        KEYS = "KEYS", "Keys"
        BAG = "BAG", "Bag / backpack"
        BOOK = "BOOK", "Book / notebook"
        CLOTHING = "CLOTHING", "Clothing"
        ELECTRONICS = "ELECTRONICS", "Other electronics"
        OTHER = "OTHER", "Other"

    class Building(models.TextChoices):
        A = "A", "Building A"
        B = "B", "Building B"
        C = "C", "Building C"
        D = "D", "Building D"
        E = "E", "Building E"
        F = "F", "Building F"
        LIBRARY = "LIBRARY", "Library"
        SPORTS = "SPORTS", "Sports center"
        CANTEEN = "CANTEEN", "Canteen"
        DORMITORY = "DORMITORY", "Dormitory"
        OUTDOOR = "OUTDOOR", "Outdoor / campus grounds"
        OTHER = "OTHER", "Other"

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reported_items"
    )

    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.FOUND)

    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)

    title = models.CharField(max_length=120)

    description = models.TextField()

    building = models.CharField(max_length=20, choices=Building.choices, default=Building.OTHER)

    # Room, floor or other detail inside the building.
    found_location = models.CharField(max_length=200)

    # When the item was lost or found (not when the post was created).
    occurred_at = models.DateTimeField(default=timezone.now)

    photo = photo_field()
    photo2 = photo_field()
    photo3 = photo_field()

    # Found item is kept at the campus security desk.
    held_by_security = models.BooleanField(default=False)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE
    )

    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def photos(self):
        return [p for p in (self.photo, self.photo2, self.photo3) if p]

    def __str__(self):
        return self.title
