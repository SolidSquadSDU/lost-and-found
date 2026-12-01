from django.contrib.auth import get_user_model
from django.test import TestCase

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
        report_item(reporter=self.reporter, title="Red umbrella", description="d", found_location="Library")
        report_item(reporter=self.reporter, title="Keys", description="d", found_location="Gym")

    def test_search_and_location_filter(self):
        response = self.client.get(self.reverse("item_list"), {"q": "umbrella"})
        self.assertContains(response, "Red umbrella")
        self.assertNotContains(response, "Keys")
        response = self.client.get(self.reverse("item_list"), {"location": "gym"})
        self.assertContains(response, "Keys")
        self.assertNotContains(response, "Red umbrella")

    def test_api_lists_items(self):
        data = self.client.get(self.reverse("item_list_api"), {"status": "AVAILABLE"}).json()
        self.assertEqual(data["count"], 2)
        self.assertEqual(data["results"][0]["title"], "Keys")

    def test_blank_report_is_rejected(self):
        self.client.force_login(self.reporter)
        self.client.post(self.reverse("report_item"), {"title": "  ", "description": "x", "found_location": "x"})
        self.assertEqual(Item.objects.count(), 2)

    def test_photo_with_bad_extension_is_rejected(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        self.client.force_login(self.reporter)
        bad = SimpleUploadedFile("evil.html", b"<script>", content_type="text/html")
        self.client.post(
            self.reverse("report_item"),
            {"title": "t", "description": "d", "found_location": "l", "photo": bad},
        )
        self.assertEqual(Item.objects.count(), 2)

    def test_pages_render(self):
        item = Item.objects.first()
        self.assertContains(self.client.get(self.reverse("item_detail", args=[item.id])), "Log in")
        self.assertEqual(self.client.get(self.reverse("signup")).status_code, 200)
        self.client.force_login(User.objects.create_user(username="c", password="p"))
        self.assertContains(self.client.get(self.reverse("item_detail", args=[item.id])), "Proof of ownership")
        self.assertEqual(self.client.get(self.reverse("report_item")).status_code, 200)
        self.assertEqual(self.client.get(self.reverse("my_claims")).status_code, 200)
        self.client.force_login(User.objects.create_user(username="s", password="p", is_staff=True))
        self.assertEqual(self.client.get(self.reverse("notification_outbox")).status_code, 200)
