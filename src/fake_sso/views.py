"""Stand-in for the external SDU SSO service.

It lives in this repo only so the demo runs without the university. It talks to
the app exactly like an external IdP would: browser redirect in, signed token out.
"""

from urllib.parse import urlencode

from django.contrib.auth.hashers import check_password
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from accounts.sso_client import issue_token

from .directory import DEMO_PASSWORD_HASH, find_account


def authorize_view(request):
    redirect_uri = request.GET.get("redirect_uri") or request.POST.get("redirect_uri", "")
    state = request.GET.get("state") or request.POST.get("state", "")
    # Only send tokens back to this site, never to an arbitrary URL.
    if not url_has_allowed_host_and_scheme(redirect_uri, allowed_hosts={request.get_host()}):
        return render(request, "fake_sso/authorize.html", {"error": "Unknown application."}, status=400)

    error = ""
    login = ""
    if request.method == "POST":
        login = request.POST.get("login", "")
        account = find_account(login)
        # Always run the hash check so a wrong login and a wrong password take the same time.
        password_ok = check_password(request.POST.get("password", ""), DEMO_PASSWORD_HASH)
        if account and password_ok:
            sep = "&" if "?" in redirect_uri else "?"
            return redirect(f"{redirect_uri}{sep}{urlencode({'token': issue_token(account), 'state': state})}")
        error = "Invalid university login or password."

    return render(
        request,
        "fake_sso/authorize.html",
        {"redirect_uri": redirect_uri, "state": state, "login_error": error, "login": login},
    )
