# Observability Plan

## Logs

All logs go to the console of each process (`runserver` and `run_worker`) in the format
`time LEVEL logger message`. The level is set with `APP_LOG_LEVEL`.

| Event | Level | Logger | Why it matters |
| --- | --- | --- | --- |
| `sso.login_success user=… staff=…` | INFO | `lostandfound.auth` | Who signed in, and with which rights |
| `sso.login_failed reason=… ip=…` | WARNING | `lostandfound.auth` | Forged token, expired token or state mismatch; possible attack |
| `item.created item=… kind=…` | INFO | `lostandfound.items` | Reporting load (including `via=api`) |
| `claim.created / approved / rejected / handed_over claim=… by=…` | INFO | `lostandfound.claims` | Audit trail of security actions |
| `claim.review_denied claim=… user=…` | WARNING | `lostandfound.claims` | Non-security user tried a protected action |
| `claim.transition_rejected claim=… error=…` | WARNING | `lostandfound.claims` | Illegal state change (for example a double approval) |
| `notification.sent id=… type=…` | INFO | `lostandfound.notifications` | Successful delivery |
| `notification.retry id=… attempts=… error=…` | WARNING | `lostandfound.notifications` | Provider problem; will be retried |
| `notification.failed id=… …` | ERROR | `lostandfound.notifications` | Gave up after 5 attempts, or recipient has no email |
| `health.notifications_stuck` / `health.database_down` | WARNING / ERROR | `lostandfound.health` | Health check found a problem |
| HTTP 403 / 404 / 500 | WARNING / ERROR | `django.request` | Errors and forbidden requests (logged by Django) |

Business history is also stored permanently: `AuditRecord` (every approval) and the
`NotificationOutbox` status, attempts and last error.

## Metrics

`GET /health/` returns:

```json
{"status": "ok", "database": "ok",
 "notifications": {"pending": 0, "failed": 0, "oldest_pending_minutes": 0}}
```

| Metric | Source | Normal |
| --- | --- | --- |
| **Age of the oldest pending notification (minutes)** | `/health/` → `oldest_pending_minutes` | Below 1 while the worker runs |
| Pending notifications | `/health/` → `pending` | Close to 0 |
| Failed notifications | `/health/` → `failed`, `/notifications/?status=FAILED` | Not growing |
| Approved claims per day | `ApprovedClaimsDailyStatistic` in `/admin/` | Business trend |

## How a failure is noticed

| Failure | Detection |
| --- | --- |
| Email provider down | `notification.retry` warnings appear in the worker log. After 15 minutes `/health/` returns `"status": "degraded"`. Security sees FAILED rows with `last_error` on `/notifications/` |
| Worker process stopped | No `notification.*` logs. `oldest_pending_minutes` grows, and `/health/` becomes `degraded` after 15 minutes |
| Database unavailable | `/health/` returns HTTP **503** `{"status": "down"}` and logs `health.database_down` |
| Attack on sign-in or permissions | Repeated `sso.login_failed` or `claim.review_denied` warnings from the same IP or user |

**Procedure:** an uptime checker (cron with `curl`, or any free uptime service) calls `/health/`
every minute and alerts the administrator when the status is not `ok`. The administrator
then checks the worker console and `/notifications/` for the error message.
