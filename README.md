# Campus Lost-and-Found System

Students, teachers, staff and security workers lose and find items on campus: ID cards, phones,
laptops, keys. Today the information is spread across chats, social media and security desks.
This system is one place to **report, search, match, claim and safely return** items. Every
handover goes through campus security.

Built by **SolidSquadSDU**.

## Main functionality

- **Sign in with the university account** (SSO login and password). No registration; the app itself stores no passwords.
- **Report a lost or found item**: category, title, description, building, place, date and time, up to 3 photos.
- **Search and filter** by lost/found, category, building, date range and status. The finder's identity is never shown.
- **Matching**: after posting a lost item, the owner sees found items with the same title.
- **Claim a found item** with a verification answer or an uploaded proof (photo or PDF, stored privately).
- **Campus security** reviews claims (approve / reject), hands the item over and records the collection time. Security also tracks items kept at the security desk.
- **Notifications**: queued in the database, delivered by a background worker with retries, and shown to each user in the in-site **Inbox**.
- **JSON API**: `GET /items/api/`, `GET /items/api/<id>/`, `POST /items/api/` (returns **201**).
- **Operations**: `/health/` endpoint, structured logs, audit log and daily statistics in `/admin/`.

## Technologies

Python 3.12+, Django 6.1, SQLite, Bootstrap 5 (CDN), Django test framework. Architecture:
layered modular monolith + job worker. Design pattern: State (claim lifecycle).

## Quick start

```bash
git clone https://github.com/SolidSquadSDU/lost-and-found.git
cd lost-and-found
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python src/manage.py migrate
python src/manage.py seed_demo       # demo accounts and sample items
python src/manage.py runserver       # terminal 1: http://127.0.0.1:8000/
python src/manage.py run_worker      # terminal 2: notification worker
```

Open http://127.0.0.1:8000/ → **Sign in with SDU** → enter a university login and password
on the SDU SSO page. Demo password for every account: `sdu12345` (fake SSO only).

| Login (ID or username) | Role |
| --- | --- |
| `210103001` / `student1`, `210103002` / `student2`, `T1001` / `teacher1` | users: report and claim items |
| `S9001` / `security1` | campus security: review claims, hand items over, notification outbox |
| `A0001` / `admin` | administrator: everything + `/admin/` |

No environment variables are needed locally. For production settings see
[docs/deployment.md](docs/deployment.md).

## Tests

```bash
cd src && python manage.py test
```

Result: **62 tests, OK**. What they protect: [docs/testing.md](docs/testing.md).

## Documentation

| Topic | Link |
| --- | --- |
| Architecture and changes since Milestone 3 | [docs/architecture.md](docs/architecture.md) |
| Container diagram | [docs/diagrams/container-diagram.md](docs/diagrams/container-diagram.md) |
| Component diagram (claims) | [docs/diagrams/component-diagram.md](docs/diagrams/component-diagram.md) |
| Deployment diagram | [docs/diagrams/deployment-diagram.md](docs/diagrams/deployment-diagram.md) |
| ADRs | [docs/adr/](docs/adr/) |
| Deployment instructions | [docs/deployment.md](docs/deployment.md) |
| Testing | [docs/testing.md](docs/testing.md) |
| Security plan | [docs/security.md](docs/security.md) |
| Observability plan | [docs/observability.md](docs/observability.md) |
| Database design | [docs/database-design.md](docs/database-design.md) |
| Claim approval event | [docs/event-driven-claims.md](docs/event-driven-claims.md) |

## Project layout

```text
lost-and-found/
├── README.md
├── requirements.txt
├── .env.example            # names of environment variables, no values
├── docs/                   # architecture, diagrams, ADRs, deployment, security, observability
└── src/
    ├── manage.py
    ├── lostandfound/       # settings, URLs, /health/
    ├── accounts/           # SSO client: sign-in, user sync
    ├── fake_sso/           # stand-in for the external SDU SSO
    ├── items/              # lost/found posts, filters, matching, API
    ├── claims/             # claims, State pattern, handover, ClaimApproved event
    ├── notifications/      # outbox, job worker, inbox
    ├── audit/              # audit log consumer
    ├── claim_stats/        # daily statistics consumer
    └── templates/          # Bootstrap UI
```

Tests are inside each module: `src/<module>/tests.py` and `src/<module>/test_*.py`.

## Known limitations

- **SSO is simulated.** `fake_sso` stands in for the SDU identity provider, with one shared demo password. The real provider needs its URL and secret ([ADR-003](docs/adr/ADR-003.md)).
- **Email is printed to the worker console.** No real SMTP provider is configured; users read notifications in the in-site Inbox. Push notifications are not implemented.
- **SQLite and the development server.** The 200-concurrent-users target has not been load-tested and needs PostgreSQL and a production WSGI server.
- **Matching is simple:** it compares titles only, with no score for category, time or place.
- Photos are checked by file extension and size only, not by decoding the image.

## Team contributions

| Member | Contribution | Repository evidence |
| --- | --- | --- |
| 240107096 Nurtaiuly Bekzat | Main implementation and final completion: State pattern and claim services, report → claim → approve flow, full website (filters, photos, claims, handover), Bootstrap UI, SSO sign-in with fake SSO, notification worker with retries, lost-item matching, security-only review, health endpoint and logging, most automated tests, Milestone 4 documentation | [8ddde09](https://github.com/SolidSquadSDU/lost-and-found/commit/8ddde09), [44e8f6d](https://github.com/SolidSquadSDU/lost-and-found/commit/44e8f6d), [PR #9](https://github.com/SolidSquadSDU/lost-and-found/pull/9), [38a37fa](https://github.com/SolidSquadSDU/lost-and-found/commit/38a37fa), [6d55fc2](https://github.com/SolidSquadSDU/lost-and-found/commit/6d55fc2), [Milestone 4 changes](https://github.com/SolidSquadSDU/lost-and-found/compare/6d55fc2...v1.0) |
| 240107013 Yelubay Zhaiyk | Bug fixes and data integrity: corrected the database design and ERD, restored database integrity tests (duplicate claim, protected deletion), audit consumer with duplicate-event protection | [PR #3](https://github.com/SolidSquadSDU/lost-and-found/pull/3), [PR #4](https://github.com/SolidSquadSDU/lost-and-found/pull/4), [PR #6](https://github.com/SolidSquadSDU/lost-and-found/pull/6), [8d78f34](https://github.com/SolidSquadSDU/lost-and-found/commit/8d78f34) |
| 240107063 Myrzabek Sherkhan | Design of the first web UI: report and claim page templates, URL wiring, UI documentation, README problem summary | [74e5857](https://github.com/SolidSquadSDU/lost-and-found/commit/74e5857), [f6ec33c](https://github.com/SolidSquadSDU/lost-and-found/commit/f6ec33c) |
| 240107121 Ahejiarheng Ehelasi | Milestone 2 container diagram and report, unit tests for `report_item` and claim services | [PR #5](https://github.com/SolidSquadSDU/lost-and-found/pull/5), [291066c](https://github.com/SolidSquadSDU/lost-and-found/commit/291066c), [8b4a22e](https://github.com/SolidSquadSDU/lost-and-found/commit/8b4a22e) |
