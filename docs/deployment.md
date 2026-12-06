# Deployment (Option B — reproducible local deployment)

Layout: [deployment diagram](diagrams/deployment-diagram.md).

## Required software

- Python **3.12 or newer** (Django 6.1 requirement)
- Git
- A web browser. Internet access is needed for Bootstrap from the jsDelivr CDN; the site works without it, only unstyled.

## 1. Get the code and install

```bash
git clone https://github.com/SolidSquadSDU/lost-and-found.git
cd lost-and-found
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Configuration (environment variables)

Local development needs **no variables**: safe development defaults are used while `DJANGO_DEBUG=1`.
Names are listed in [`.env.example`](../.env.example). Secrets are never stored in the repository.

| Variable | Default | Required when |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | development-only value | **Always in production.** The app refuses to start with `DJANGO_DEBUG=0` without it |
| `DJANGO_DEBUG` | `1` | Set `0` in production |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,testserver` | Production host name |
| `SSO_AUTHORIZE_URL` | `/sso/authorize/` (bundled fake SSO) | Real SDU SSO URL |
| `SSO_SHARED_SECRET` | derived from the secret key | Secret agreed with the SSO provider |
| `APP_LOG_LEVEL` | `INFO` | Optional |

Example for a production-like run:

```bash
export DJANGO_DEBUG=0
export DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')"
export DJANGO_ALLOWED_HOSTS=lostfound.sdu.edu.kz
```

## 3. Database setup

SQLite needs no server. Migrations create `src/db.sqlite3`:

```bash
python src/manage.py migrate
python src/manage.py seed_demo       # optional: demo accounts and sample items
```

## 4. Build / check

There is no compile step. Verify configuration and migrations:

```bash
python src/manage.py check
python src/manage.py makemigrations --check --dry-run
```

## 5. Test

```bash
cd src && python manage.py test
```

Expected: `Ran 62 tests ... OK`. Details: [testing.md](testing.md).

## 6. Start

Two processes, each in its own terminal, both from the repository root with the virtual environment active:

```bash
python src/manage.py runserver        # web application, http://127.0.0.1:8000/
```

```bash
python src/manage.py run_worker       # job worker, delivers notifications every 30 s
```

Open http://127.0.0.1:8000/ → **Sign in with SDU** → enter a university login and password on the
SDU SSO page. Login is the ID or the username: `210103001` / `student1`, `210103002` / `student2`,
`T1001` / `teacher1` (users), `S9001` / `security1` (campus security), `A0001` / `admin` (administrator).
Demo password for every account: `sdu12345` (checked only by the fake SSO).

Health check: http://127.0.0.1:8000/health/

## Where things run

| Part | Location |
| --- | --- |
| Web application + fake SSO | `runserver` process, port 8000 |
| Job worker | `run_worker` process |
| Database | `src/db.sqlite3` |
| Uploaded item photos | `src/media/` (served by Django only while `DEBUG=1`) |
| Claim proof files | `src/private/` (served only through an access-checked view) |
