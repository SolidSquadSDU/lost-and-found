from django.contrib.auth import get_user_model
from datetime import datetime

from django.test import TestCase
from django.utils import timezone

from items.models import Item
from items.services import report_item

User = get_user_model()


class ReportItemTests(TestCase):

    def setUp(self):
        self.reporter = User.objects.create_user(username="reporter", password="pass")

    def test_report_item_saves_item(self):
        item = report_item(
            reporter=self.reporter,
            title="Black backpack",
            description="Has a laptop inside",
            found_location="Library",
        )
        self.assertEqual(Item.objects.count(), 1)
        self.assertEqual(item.title, "Black backpack")
        self.assertEqual(item.reporter, self.reporter)

    def test_reported_item_starts_as_available(self):
        item = report_item(
            reporter=self.reporter,
            title="Keys",
            description="Two keys",
            found_location="Gym",
        )
        self.assertEqual(item.status, Item.Status.AVAILABLE)


class ItemViewTests(TestCase):
    def setUp(self):
        from django.urls import reverse

        self.reverse = reverse
        self.reporter = User.objects.create_user(username="reporter", password="pass")
        report_item(
            reporter=self.reporter, title="Red umbrella", description="d", found_location="2nd floor",
            building=Item.Building.LIBRARY, category=Item.Category.OTHER,
            occurred_at=timezone.make_aware(datetime(2026, 11, 1, 10, 0)),
        )
        report_item(
            reporter=self.reporter, title="Silver keys", description="d", found_location="Locker",
            building=Item.Building.SPORTS, category=Item.Category.KEYS,
        )

    def test_search_and_filters(self):
        response = self.client.get(self.reverse("item_list"), {"q": "umbrella"})
        self.assertContains(response, "Red umbrella")
        self.assertNotContains(response, "Silver keys")
        for params in ({"building": "SPORTS"}, {"category": "KEYS"}, {"date_from": "2026-11-02"}):
            response = self.client.get(self.reverse("item_list"), params)
            self.assertContains(response, "Silver keys")
            self.assertNotContains(response, "Red umbrella")
        response = self.client.get(self.reverse("item_list"), {"date_to": "2026-11-01"})
        self.assertContains(response, "Red umbrella")
        self.assertNotContains(response, "Silver keys")

    def test_invalid_date_does_not_crash(self):
        response = self.client.get(self.reverse("item_list"), {"date_from": "2026-13-40"})
        self.assertEqual(response.status_code, 302)

    def test_finder_is_not_shown(self):
        item = Item.objects.get(title="Silver keys")
        self.assertNotContains(self.client.get(self.reverse("item_detail", args=[item.id])), "reporter")
        data = self.client.get(self.reverse("item_detail_api", args=[item.id])).json()
        self.assertNotIn("reporter", data)

    def test_api_post_creates_item_201(self):
        payload = {
            "kind": "FOUND", "category": "PHONE", "title": "iPhone", "description": "Blue case",
            "building": "A", "found_location": "A101", "occurred_at": "2026-12-01T10:00",
        }
        self.assertEqual(self.client.post(self.reverse("item_list_api"), payload).status_code, 401)
        self.client.force_login(self.reporter)
        response = self.client.post(self.reverse("item_list_api"), payload)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["title"], "iPhone")
        self.assertEqual(self.client.post(self.reverse("item_list_api"), {"title": "x"}).status_code, 400)

    def test_lost_post_shows_matching_found_items(self):
        self.client.force_login(User.objects.create_user(username="owner"))
        response = self.client.post(
            self.reverse("report_item"),
            {
                "kind": "LOST", "category": "OTHER", "title": "umbrella", "description": "Mine",
                "building": "LIBRARY", "found_location": "Reading room", "occurred_at": "2026-11-01T09:00",
            },
            follow=True,
        )
        self.assertContains(response, "1 possible match")
        self.assertContains(response, "Red umbrella")
        self.assertNotContains(response, "Silver keys")

    def test_api_lists_items(self):
        data = self.client.get(self.reverse("item_list_api"), {"status": "AVAILABLE"}).json()
        self.assertEqual(data["count"], 2)
        self.assertEqual(data["results"][0]["title"], "Silver keys")

    def test_blank_report_is_rejected(self):
        self.client.force_login(self.reporter)
        self.client.post(self.reverse("report_item"), {
            "kind": "FOUND", "category": "OTHER", "title": "  ", "description": "x",
            "building": "A", "found_location": "x", "occurred_at": "2026-12-01T10:00",
        })
        self.assertEqual(Item.objects.count(), 2)

    def test_photo_with_bad_extension_is_rejected(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        self.client.force_login(self.reporter)
        bad = SimpleUploadedFile("evil.html", b"<script>", content_type="text/html")
        self.client.post(
            self.reverse("report_item"),
            {"kind": "FOUND", "category": "OTHER", "title": "t", "description": "d", "building": "A",
             "found_location": "l", "occurred_at": "2026-12-01T10:00", "photo": bad},
        )
        self.assertEqual(Item.objects.count(), 2)

    def test_pages_render(self):
        item = Item.objects.first()
        self.assertContains(self.client.get(self.reverse("item_detail", args=[item.id])), "Sign in with SDU")
        self.client.force_login(User.objects.create_user(username="c", password="p"))
        self.assertContains(self.client.get(self.reverse("item_detail", args=[item.id])), "Verification")
        self.assertEqual(self.client.get(self.reverse("report_item")).status_code, 200)
        self.assertEqual(self.client.get(self.reverse("my_claims")).status_code, 200)
        self.client.force_login(User.objects.create_user(username="s", password="p", is_staff=True))
        self.assertEqual(self.client.get(self.reverse("notification_outbox")).status_code, 200)
