# Campus Lost-and-Found System

Students, teachers, staff, and security workers often lose or find personal items on campus. Information is currently spread across messaging groups, social media, and security desks. The Campus Lost-and-Found System provides one place to report, search for, match, claim, and safely return items.

Built by Solid Squad.

## Working prototype

One coherent flow is implemented: **report a found item → claim it → approve the claim**.

| Step | What happens |
| --- | --- |
| Input | Web forms or `demo_claim_flow` |
| Logic | `items.services` + `claims.services` + State pattern transitions |
| Storage | Django models (`Item`, `Claim`, `NotificationOutbox`, `HandoverTask`) in SQLite |
| Result | Pages under `/items/` and `/claims/`; also `/admin/` |

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python src/manage.py migrate
python src/manage.py demo_claim_flow
python src/manage.py runserver
```

Open http://127.0.0.1:8000/

Demo users (password `pass123` for both):

- `reporter` — reports items and approves/rejects claims
- `claimant` — submits claims

CLI demo still works:

```text
Demo claim flow completed
Item #1: Black backpack [CLAIMED]
Claim #1: APPROVED by claimant
Notification: CLAIM_CREATED [PENDING]
Notification: CLAIM_APPROVED [PENDING]
```

## Features

- Sign up (`/signup/`) and log in; report found items with an optional photo (jpg/png/gif/webp, ≤ 5 MB).
- Item list with search, location and status filters, pagination.
- Claim with reason + proof of ownership. Only the item reporter or staff can approve/reject;
  approving one claim rejects the other pending claims on that item.
- Claim page (`/claims/<id>/`) with notification history and handover: the reporter marks the
  item as returned when the owner collects it (`HandoverTask` → COMPLETED, item → RETURNED).
- **Claims to review** (your items) and **My claims** pages.
- Notifications: `python src/manage.py send_notifications` emails every PENDING outbox row and
  marks it SENT/FAILED (users without email → FAILED). Staff can also do this at `/notifications/`.
- Read-only JSON API: `/items/api/` (same filters + `page`) and `/items/api/<id>/`.

Production settings come from env vars: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, `DJANGO_ALLOWED_HOSTS`.
Uploaded photos are served by Django only when `DEBUG` is on.

Not done yet: University SSO login (needs the IdP details) and a campus map picker.

## Claim approval event

After approval commits, `approve_claim()` publishes `ClaimApproved` through a
shared Django signal. `HandoverTaskConsumer` creates one pending collection task,
with database uniqueness preventing duplicate processing. Tasks are visible in
Django Admin under **Claims → Handover tasks**.

Apply the new migration with `python src/manage.py migrate`. Run the event tests
with `python src/manage.py test claims.test_events -v 2`.

See [the event and consumer guide](docs/event-driven-claims.md) for the event
payload, teammate subscription examples, duplicate protection, and delivery limits.

## Design pattern: State

- **Problem:** Approve and reject behave differently depending on the claim lifecycle stage. Illegal moves (for example approving an already rejected claim) must be blocked, and approval must also mark the item as claimed.
- **Pattern used:** State (behavioral).
- **Participants:** `ClaimState`, `PendingState`, `ApprovedState`, `RejectedState`, and `get_claim_state()` in `src/claims/states.py`. Services call the current state instead of branching on status inline.
- **Why a simpler direct solution was insufficient:** Putting `if claim.status == ...` checks in services/views would scatter transition rules, duplicate side effects (item status + notification outbox), and make illegal transitions easy to miss as the lifecycle grows.

Short `# State pattern:` comments in `src/claims/states.py` and `src/claims/services.py` mark where the pattern is applied.

## Project layout

```text
lost-and-found/
├── README.md
├── docs/
└── src/
    ├── manage.py
    ├── templates/        # simple HTML UI
    ├── lostandfound/
    ├── items/
    ├── claims/
    ├── notifications/
    ├── audit/            # ClaimApproved audit log
    └── claim_stats/      # daily approved-claims counter
```

## Architecture notes

Planned apps: `accounts`, `items`, `matching`, `claims`, `notifications`.

This prototype implements the report-and-claim path with `items`, `claims`, and `notifications` only.

- [Architecture](docs/architecture.md)
- [ADR-001: Django modular monolith](docs/adr_001.md)
