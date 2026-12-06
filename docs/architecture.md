# Architecture — Campus Lost-and-Found System

## 1. Overview

The system is a **layered modular monolith** built with Django ([ADR-001](adr/ADR-001.md)).
One web application holds all business modules and one database. A separate **Job Worker**
process delivers notifications in the background ([ADR-004](adr/ADR-004.md)).

| Layer | Contents |
| --- | --- |
| Presentation | Django views, Bootstrap templates, JSON API (`items.views`) |
| Application | `*/services.py`: report item, create / approve / reject / hand over claim, deliver notifications |
| Domain | Models, claim State pattern ([ADR-002](adr/ADR-002.md)), `ClaimApproved` event |
| Infrastructure | Django ORM + SQLite, SSO client (`accounts/sso_client.py`, [ADR-003](adr/ADR-003.md)), email delivery |

| Module (`src/`) | Responsibility |
| --- | --- |
| `items` | Lost and found posts, filters, title matching for lost posts, custody at the security desk |
| `claims` | Claim verification, State pattern, handover records, `ClaimApproved` event |
| `notifications` | Outbox queue, Job Worker, in-site Inbox, queue metrics |
| `accounts` | Sign-in through university SSO; users are created from SSO data, no passwords |
| `fake_sso` | Stand-in for the external SDU SSO service: university login and password form, signed token |
| `audit`, `claim_stats` | Consumers of `ClaimApproved`: audit log, daily statistics |
| `lostandfound` | Settings, URLs, `/health/` endpoint |

## 2. Diagrams

- [Container diagram](diagrams/container-diagram.md)
- [Component diagram — claims module](diagrams/component-diagram.md)
- [Deployment diagram](diagrams/deployment-diagram.md)
- [Database design and ERD](database-design.md)
- [Claim approval event](event-driven-claims.md)

## 3. Architecture changes since Milestone 3

| # | What changed | Why | Driven by |
| --- | --- | --- | --- |
| 1 | **Authentication:** Django username/password login was replaced by an SSO client in `accounts`. The `fake_sso` app plays the university SSO with its own login and password form. Registration and password storage in the app were removed. | The requirements forbid local passwords and registration. The prototype still needs a sign-in flow without access to the real SDU SSO. | FR-6, CON-1, [ADR-003](adr/ADR-003.md) |
| 2 | **Notification delivery:** the outbox only stored events. Now a separate Job Worker (`run_worker`) sends them, retries provider errors up to 5 times and records the result. An in-site Inbox shows the same notifications. | Reporting and claiming must keep working during a 15-minute provider outage. A synchronous send would block or fail user requests. | Quality scenario 2, [ADR-004](adr/ADR-004.md) |
| 3 | **Event-driven approval:** `approve_claim()` publishes `ClaimApproved` after commit. Four independent consumers react: handover task, notification, audit, statistics. | Team members could add behaviour without changing the claims module. Each consumer is idempotent, so a repeated event has no repeated effect. | Module boundaries, resilience |
| 4 | **Claim review by security only + Handed Over state:** only staff (campus security) approve, reject and hand over. A new `HANDED_OVER` state records `collected_at`. | Previously any signed-in user could approve any claim (found during review). The requirements route every handover through security. | FR-3, FR-4, security defect |
| 5 | **Transaction fixes:** claim creation and rejection are atomic. Approval locks the item and rejects competing claims. Duplicate claims return a validation error. | Two claims on one item could both be approved, and partial writes were possible. | Implementation defects, data integrity |
| 6 | **Items extended:** lost or found posts, category, building, date and time, up to 3 photos, kept-at-security flag. Lost posts show found items with the same title. | The Milestone 3 item model could not express the required post data or filters. | FR-1, FR-2, FR-5 |
| 7 | **Privacy:** the finder is never shown in pages or the API. Claim proof files are stored outside the public media folder. | Personal data of finders and claimants must not be exposed. | FR-5, IT department need |
| 8 | **Observability:** structured log events and a `/health/` endpoint with notification-queue metrics. | The operations team must notice failures of external services. | Support team need |

## 4. Quality attributes

| Attribute | How the architecture supports it |
| --- | --- |
| Availability during notification outage | Business change and outbox row are written in one transaction. The worker retries later, and `/health/` reports `degraded` if a notification waits longer than 15 minutes. |
| Performance of item creation | `POST /items/api/` runs one short insert and returns **201**. Matching and notifications are not part of the request. |
| Security | SSO-only sign-in, role check for security actions, private proof files. See [security.md](security.md). |
| Data location (CON-2) | All data and uploads are on the application host, which runs on university servers in Kazakhstan. |

## 5. Related documents

[Deployment](deployment.md) · [Security plan](security.md) · [Observability plan](observability.md) · [ADRs](adr/)
