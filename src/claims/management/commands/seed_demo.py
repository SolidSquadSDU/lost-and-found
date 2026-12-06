from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.services import sync_user
from claims.services import create_claim
from fake_sso.directory import ACCOUNTS
from items.models import Item
from items.services import report_item

K, C, B = Item.Kind, Item.Category, Item.Building

ITEMS = [
    # reporter, kind, category, building, place, title, description, days ago, at security
    ("teacher1", K.FOUND, C.BAG, B.LIBRARY, "2nd floor, reading room", "Black backpack", "Nike backpack with a blue keychain", 1, True),
    ("teacher1", K.FOUND, C.PHONE, B.CANTEEN, "Table near the window", "iPhone 13", "Blue case, cracked screen protector", 2, True),
    ("security1", K.FOUND, C.ID_CARD, B.A, "Main entrance", "Student ID card", "SDU card, name starts with A.", 0, True),
    ("student1", K.FOUND, C.KEYS, B.SPORTS, "Locker room", "Silver keys", "Three keys on a red ring", 3, False),
    ("student1", K.FOUND, C.OTHER, B.E, "Room E305", "Water bottle", "Green metal bottle with stickers", 4, False),
    ("student2", K.LOST, C.LAPTOP, B.C, "Room C201", "MacBook Air", "Silver, sticker of a cat on the lid", 1, False),
    ("student2", K.LOST, C.BAG, B.LIBRARY, "Library", "Backpack", "Black backpack, blue keychain", 1, False),
]


class Command(BaseCommand):
    help = "Create the fake-SSO demo users and sample lost/found items. Safe to re-run."

    @transaction.atomic
    def handle(self, *args, **options):
        users = {acc["username"]: sync_user(acc) for acc in ACCOUNTS.values()}
        for acc in ACCOUNTS.values():
            self.stdout.write(f"User {acc['username']} ({acc['role']}) — sign in via /accounts/login/")

        now = timezone.now()
        for reporter, kind, category, building, place, title, description, days, at_security in ITEMS:
            if Item.objects.filter(title=title, reporter=users[reporter]).exists():
                continue
            report_item(
                reporter=users[reporter], kind=kind, category=category, building=building,
                found_location=place, title=title, description=description,
                occurred_at=now - timedelta(days=days), held_by_security=at_security,
            )

        # One pending claim so security has something to review.
        backpack = Item.objects.get(title="Black backpack", reporter=users["teacher1"])
        if backpack.status == Item.Status.AVAILABLE and not backpack.claims.filter(claimant=users["student2"]).exists():
            create_claim(
                item=backpack,
                claimant=users["student2"],
                reason="It is my backpack, I lost it in the library yesterday.",
                proof_details="Inside: a grey laptop and a math notebook with my name.",
            )

        self.stdout.write(self.style.SUCCESS(f"Items in database: {Item.objects.count()}"))
