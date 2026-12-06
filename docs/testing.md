# Automated Tests

**Command** (from the repository root, virtual environment active):

```bash
cd src && python manage.py test
```

**Final result:** `Ran 62 tests in ~18s — OK`. Tests use Django's isolated test database and need no
external services.

Test code lives next to each module: `src/<module>/tests.py` and `src/<module>/test_*.py`.

## Required categories

| Category | Test | Protected behaviour |
| --- | --- | --- |
| Successful business operation | `claims.test_events…test_approval_publishes_event_and_creates_handover_task` | Approval marks claim APPROVED and item CLAIMED, publishes `ClaimApproved` after commit, creates the handover task |
| Successful business operation | `claims.test_views…test_handover_records_collection_time` | Security approves and hands over: claim HANDED_OVER, `collected_at` saved, item RETURNED |
| Validation / business-rule failure | `claims.tests…test_reporter_cannot_claim_own_item`, `claims.test_views…test_claim_needs_proof_text_or_file`, `…test_lost_item_cannot_be_claimed` | Claim rules from FR-3 are enforced |
| Edge case | `claims.test_views…test_approving_one_claim_rejects_others_and_blocks_second_approve` | Two claims on one item: approving one rejects the other, and the second can never be approved |
| Edge case | `items.tests…test_invalid_date_does_not_crash`, `claims.test_views…test_cannot_hand_over_pending_claim` | Bad input and illegal transitions are handled without errors or data changes |
| Repository / integration | `claims.test_database…test_duplicate_claim_is_rejected`, `…test_item_with_claim_cannot_be_deleted` | Database constraints: unique claim per user and item, protected deletion |
| Integration | `accounts.tests…test_student_signs_in_without_password` | Full SSO round trip: app → fake SSO → signed token → user created without a password |
| Integration | `items.tests…test_api_post_creates_item_201` | API returns 401 without sign-in, 201 on create, 400 on invalid data |
| Resilience: unavailable dependency | `notifications.tests.WorkerRetryTests…test_provider_outage_keeps_row_pending_then_sends` | Provider is down: claim is still created, notification stays queued and is sent when the provider returns |
| Resilience: unavailable dependency | `lostandfound.tests…test_degraded_when_notifications_stuck_over_15_minutes` | `/health/` reports `degraded` after a 15-minute backlog |
| Resilience: repeated event | `claims.test_events…test_duplicate_delivery_creates_only_one_handover_task`, `notifications.tests…test_duplicate_delivery_creates_one_notification`, `claim_stats.tests…test_same_event_published_twice_is_counted_once` | The same event delivered twice has one effect |
| Resilience: failed operation | `claims.test_events…test_failed_approval_rolls_back_changes_and_does_not_publish` | A failed approval leaves no partial data and publishes nothing |
| Resilience: unauthorized user | `claims.test_views…test_stranger_cannot_approve`, `…test_finder_cannot_approve_only_security`, `…test_proof_file_is_private`, `accounts.tests…test_forged_token_is_rejected`, `…test_wrong_password_is_rejected` | Only security can review. Proof files are private. Forged sign-ins and wrong passwords are rejected |

## Tests per module

| File | Tests | Focus |
| --- | --- | --- |
| `accounts/tests.py` | 7 | SSO sign-in with ID or username, wrong password, roles, forged token, wrong state, open-redirect protection, no registration |
| `items/tests.py` | 11 | Reporting, filters, matching, API 201, finder privacy, file validation |
| `claims/tests.py` | 6 | State transitions through services |
| `claims/test_views.py` | 12 | Permissions, handover, proof files, edge cases |
| `claims/test_events.py` | 6 | `ClaimApproved` publication, rollback, duplicate delivery |
| `claims/test_database.py` | 3 | Database constraints |
| `notifications/tests.py`, `test_database.py` | 11 | Outbox, delivery, retries, inbox |
| `audit/test_approval_audit.py` | 2 | Audit consumer and duplicate protection |
| `claim_stats/tests.py` | 2 | Statistics consumer and duplicate protection |
| `lostandfound/tests.py` | 2 | Health endpoint |
