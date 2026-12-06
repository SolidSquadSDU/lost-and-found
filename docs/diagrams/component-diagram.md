# Component Diagram (C4 Level 3) — Claims module

The claims module holds the most important workflow: verify ownership, approve, hand over.

```mermaid
flowchart TB
    subgraph presentation["Presentation"]
        views["<b>claims.views</b><br/>create / approve / reject / hand over,<br/>claim detail, proof download"]
        forms["<b>ClaimForm</b><br/>reason, verification answer or proof file"]
    end

    subgraph application["Application"]
        services["<b>claims.services</b><br/>create_claim · approve_claim · reject_claim · complete_handover<br/>can_review_claim (security only) · can_view_claim"]
        publisher["<b>publish_claim_approved</b><br/>Django signal, sent on_commit"]
    end

    subgraph domain["Domain"]
        states["<b>State pattern</b> (claims.states)<br/>PendingState → Approved / Rejected<br/>ApprovedState → HandedOver"]
        models["<b>Claim · HandoverTask</b><br/>unique (item, claimant)"]
        event["<b>ClaimApproved</b> event<br/>event_id, claim, item, users"]
    end

    subgraph consumers["Event consumers (idempotent)"]
        handover["HandoverTaskConsumer<br/>claims"]
        notify["ApprovalNotificationConsumer<br/>notifications"]
        audit["ApprovalAuditConsumer<br/>audit"]
        stats["ApprovedClaimsStatisticsConsumer<br/>claim_stats"]
    end

    outbox[("NotificationOutbox<br/>notifications")]
    db[("Database")]

    views --> forms
    views --> services
    services --> states
    states --> models
    services -- "CLAIM_CREATED / CLAIM_REJECTED<br/>same transaction" --> outbox
    services --> event
    event --> publisher
    publisher --> handover
    publisher --> notify
    publisher --> audit
    publisher --> stats
    notify -- "CLAIM_APPROVED" --> outbox
    models --> db
    outbox --> db
```

| Component | Responsibility |
| --- | --- |
| `claims.views` | HTTP handling, permission check (only campus security reviews), logging |
| `claims.services` | Transactions and business rules: one claim per user and item, only found and available items, item locked during approval, other pending claims rejected on approval |
| `claims.states` | Allowed transitions; any illegal transition raises `ClaimTransitionError` |
| Publisher + consumers | After commit, `ClaimApproved` is delivered to four consumers; each is protected against duplicate delivery |
| `NotificationOutbox` | Durable queue read by the Job Worker |
