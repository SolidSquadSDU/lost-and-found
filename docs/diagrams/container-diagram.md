# Container Diagram (C4 Level 2)

Implemented system, final version.

```mermaid
flowchart TB
    user["👤 User<br/>student, teacher, staff"]
    security["👮 Campus security<br/>staff role"]
    admin["🛠 System administrator"]

    subgraph system["Campus Lost-and-Found System"]
        web["<b>Web Application</b><br/>Django 6.1, Python<br/>Server-rendered pages (Bootstrap) + JSON API<br/>items · claims · accounts · notifications · audit · claim_stats"]
        worker["<b>Job Worker</b><br/>Django management command run_worker<br/>Delivers queued notifications, retries failures"]
        db[("<b>Database</b><br/>SQLite<br/>Users, items, claims, outbox,<br/>handover tasks, audit, statistics")]
        files[("<b>File storage</b><br/>media/ — item photos (public)<br/>private/ — claim proofs (access-checked)")]
    end

    sso["<b>University SSO</b><br/>External identity provider<br/>(fake_sso app in the prototype)"]
    mail["<b>Email provider</b><br/>External SMTP / push service<br/>(console backend in the prototype)"]

    user -- "HTTPS: browse, report, claim" --> web
    security -- "HTTPS: review claims, hand over" --> web
    admin -- "HTTPS: /admin, /health" --> web
    web -- "Browser redirect + signed token" --> sso
    web -- "ORM read/write" --> db
    web -- "Upload / read files" --> files
    worker -- "Read outbox, record delivery state" --> db
    worker -- "Send email" --> mail
```

| Container | Responsibility |
| --- | --- |
| Web Application | UI, JSON API, business rules, writes business data and outbox rows in one transaction |
| Job Worker | Background delivery of notifications with retries; reporting and claiming never wait for it |
| Database | System of record (SQLite in the prototype) |
| File storage | Item photos are public; claim proof files are private and served only after a permission check |
| University SSO | Only way to sign in; the app has no passwords or registration |
| Email provider | Receives notifications from the worker; users also see them in the in-site Inbox |
