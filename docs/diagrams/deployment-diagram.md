# Deployment Diagram

Reproducible local deployment (Option B). A university server in Kazakhstan uses the same
layout: one Linux host with the two Python processes, the SQLite file and the upload folders.

```mermaid
flowchart LR
    subgraph client["User device"]
        browser["Web browser<br/>(desktop or phone)"]
    end

    subgraph host["Application host — Linux/macOS, Python 3.12+"]
        subgraph venv["Python virtual environment (.venv)"]
            web["<b>Web process</b><br/>python src/manage.py runserver<br/>port 8000"]
            worker["<b>Worker process</b><br/>python src/manage.py run_worker"]
        end
        db[("src/db.sqlite3")]
        media[("src/media/<br/>item photos")]
        private[("src/private/<br/>claim proofs")]
        env["Environment variables<br/>DJANGO_SECRET_KEY, SSO_SHARED_SECRET, ..."]
    end

    subgraph external["External systems"]
        sso["University SSO<br/>(fake_sso at /sso/ in the prototype)"]
        mail["Email provider<br/>(console output in the prototype)"]
        cdn["jsDelivr CDN<br/>Bootstrap CSS/JS"]
    end

    browser -- "HTTP :8000" --> web
    browser -- "redirect" --> sso
    browser -- "CSS/JS" --> cdn
    web --> db
    web --> media
    web --> private
    worker --> db
    worker -- "SMTP" --> mail
    env -.-> web
    env -.-> worker
```

| Node | Runs |
| --- | --- |
| User device | Browser only; no installed client |
| Application host | Web process, worker process, SQLite file, upload folders, secrets in environment variables |
| University SSO | Identity provider (login + password); in the prototype the `fake_sso` app is served by the same web process at `/sso/` |
| Email provider | Real SMTP in production; prototype prints emails to the worker console |
