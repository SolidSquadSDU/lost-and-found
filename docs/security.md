# Security Plan

| # | Risk (specific to this system) | Control | Where |
| --- | --- | --- | --- |
| 1 | A non-university person creates posts or claims | Every create action requires sign-in. Sign-in is only possible through university SSO; there is no registration or password | `@login_required`, `accounts/views.py`, ADR-003 |
| 2 | Forged or replayed SSO response signs someone in as another user or as admin | The SSO checks the university login and password (PBKDF2 hash, the app never receives the password). The token is signed with `SSO_SHARED_SECRET` and valid for 120 s. A random `state` is bound to the session and checked on callback. The fake SSO redirects only to this site | `accounts/sso_client.py`, `fake_sso/views.py` |
| 3 | Any user approves a claim and takes someone else's item | Approve, reject, hand over and the review list are allowed for campus security (staff) only. Others get HTTP 403, and the attempt is logged as `claim.review_denied` | `claims.services.can_review_claim`, `claims/views.py` |
| 4 | A user reads another person's claim or uploaded proof (ID photo, receipt) | Claim pages and proof files are visible only to the claimant and security. Proof files are stored in `src/private/`, outside the public media folder, and served by an access-checked view | `can_view_claim`, `claims.views.claim_proof_view` |
| 5 | Finder's personal data is exposed (FR-5) | Item pages and the JSON API never include the reporter | `items/views.py::_item_json`, `items/detail.html` |
| 6 | Malicious file upload (HTML or script disguised as a photo) or oversized files | Extension allow-list (images; PDF for proofs) and a 5 MB limit per file | `items/models.py`, `items/forms.py`, `claims/forms.py` |
| 7 | Secret key or SSO secret leaks through the repository | Secrets are read from environment variables only. The app refuses to start in production (`DJANGO_DEBUG=0`) without `DJANGO_SECRET_KEY`. `.env`, the database and uploads are git-ignored | `lostandfound/settings.py`, `.gitignore` |
| 8 | Cross-site request forgery changes data from another site | Every state-changing request is a POST protected by Django CSRF middleware | `CsrfViewMiddleware`, `{% csrf_token %}` |
| 9 | Open redirect after sign-in sends users to a phishing site | `next` and `redirect_uri` are accepted only for this host | `url_has_allowed_host_and_scheme` in `accounts` and `fake_sso` |

## Planned for production

- HTTPS with `SESSION_COOKIE_SECURE` and `CSRF_COOKIE_SECURE`.
- Replace the fake SSO with the real SDU OAuth2/OIDC flow (ADR-003).
- Data stays on university servers in Kazakhstan (CON-2).
