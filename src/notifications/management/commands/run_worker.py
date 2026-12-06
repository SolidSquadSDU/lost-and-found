import time

from django.core.management.base import BaseCommand

from notifications.services import deliver_pending


class Command(BaseCommand):
    help = "Job worker: keep delivering queued notifications and retry provider failures."

    def add_arguments(self, parser):
        parser.add_argument("--interval", type=int, default=30, help="Seconds between runs.")
        parser.add_argument("--once", action="store_true", help="Process the queue once and exit.")

    def handle(self, *args, interval, once, **options):
        self.stdout.write(f"Notification worker started (every {interval}s). Ctrl+C to stop.")
        try:
            while True:
                sent, failed = deliver_pending()
                if sent or failed:
                    self.stdout.write(f"Sent: {sent}, failed: {failed}")
                if once:
                    return
                time.sleep(interval)
        except KeyboardInterrupt:
            self.stdout.write("Worker stopped.")
