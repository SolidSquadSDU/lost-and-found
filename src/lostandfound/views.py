import logging

from django.db import DatabaseError, connection
from django.http import JsonResponse

from notifications.services import queue_metrics

logger = logging.getLogger("lostandfound.health")

# Notification provider outage tolerated by the requirements (Scenario 2).
STUCK_QUEUE_MINUTES = 15


def health_view(request):
    """Health check for an uptime monitor: database + notification queue."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        queue = queue_metrics()
    except DatabaseError:
        logger.exception("health.database_down")
        return JsonResponse({"status": "down", "database": "error"}, status=503)

    degraded = queue["oldest_pending_minutes"] > STUCK_QUEUE_MINUTES
    if degraded:
        logger.warning("health.notifications_stuck oldest_pending_minutes=%s", queue["oldest_pending_minutes"])
    return JsonResponse(
        {
            "status": "degraded" if degraded else "ok",
            "database": "ok",
            "notifications": queue,
        }
    )
