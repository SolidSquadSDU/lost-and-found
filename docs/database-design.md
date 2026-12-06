# Database Design

**Database:** SQLite through the Django ORM (PostgreSQL is planned for production, ADR-001).
The schema is defined in each module's `models.py` and versioned in its `migrations/` folder.

## ERD

```mermaid
erDiagram
    USER ||--o{ ITEM : reports
    USER ||--o{ CLAIM : submits
    ITEM ||--o{ CLAIM : receives
    CLAIM ||--o| HANDOVER_TASK : "has"
    CLAIM ||--o{ NOTIFICATION_OUTBOX : queues

    USER {
        int id PK
        string username UK "from SSO"
        string email
        bool is_staff "security role"
        string password "unusable (SSO only)"
    }
    ITEM {
        int id PK
        int reporter_id FK
        string kind "FOUND | LOST"
        string category
        string title
        text description
        string building
        string found_location "room / place"
        datetime occurred_at
        file photo "photo, photo2, photo3"
        bool held_by_security
        string status "AVAILABLE | CLAIMED | RETURNED"
        datetime created_at
    }
    CLAIM {
        int id PK
        int item_id FK
        int claimant_id FK
        text reason
        text proof_details
        file proof_file "private storage"
        string status "PENDING | APPROVED | REJECTED | HANDED_OVER"
        datetime collected_at
        datetime created_at
    }
    HANDOVER_TASK {
        int id PK
        int claim_id "FK, UK"
        uuid source_event_id UK
        string status "PENDING | COMPLETED"
        datetime approved_at
    }
    NOTIFICATION_OUTBOX {
        int id PK
        int claim_id FK
        string event_type "CLAIM_CREATED | CLAIM_APPROVED | CLAIM_REJECTED"
        string status "PENDING | SENT | FAILED"
        int attempts
        string last_error
        datetime processed_at
    }
```

Consumer tables (not linked by foreign keys, they reference IDs from the event):
`audit_auditrecord` (unique `event_id`), `claim_stats_processedevent` (unique `consumer_name, event_id`),
`claim_stats_approvedclaimsdailystatistic` (unique `date`).

Editable source: [database-erd.dbml](database-erd.dbml). The [PNG](database-erd.png) shows the Milestone 3 subset.

## Integrity rules

| Rule | Implementation |
| --- | --- |
| One claim per user and item | `UniqueConstraint(item, claimant)`; the service returns a validation error instead of a crash |
| One notification per claim and event type | `UniqueConstraint(claim, event_type)` |
| One handover task per claim and event | unique `claim`, unique `source_event_id` |
| History is never deleted by accident | Foreign keys use `on_delete=PROTECT` |
| Only found, available items can be claimed; the reporter cannot claim their own item | `claims.services.create_claim()` |
| Only one claim per item is approved | Item row locked with `select_for_update()` during approval; State pattern checks the item status; competing claims are rejected |
| Claim transitions | State pattern (`claims/states.py`, ADR-002) |
| Business change and its notification are saved together | `@transaction.atomic` services ([ADR-004](adr/ADR-004.md)) |

## Verification

```bash
cd src && python manage.py test claims.test_database notifications.test_database
```
