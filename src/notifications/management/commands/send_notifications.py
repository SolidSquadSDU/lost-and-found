from django.core.management.base import BaseCommand

from notifications.services import deliver_pending


class Command(BaseCommand):
    help = "Send all PENDING notifications by email and mark them SENT or FAILED."

    def handle(self, *args, **options):
        sent, failed = deliver_pending()
        self.stdout.write(self.style.SUCCESS(f"Sent: {sent}, failed: {failed}"))
