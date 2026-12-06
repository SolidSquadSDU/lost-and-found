import logging
import secrets

from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from .services import sync_user
from .sso_client import SSOError, build_authorize_url, verify_token

logger = logging.getLogger("lostandfound.auth")


def _safe_next(request, url):
    if url and url_has_allowed_host_and_scheme(url, allowed_hosts={request.get_host()}):
        return url
    return reverse("item_list")


def sso_login_view(request):
    """Start sign-in: remember where to return, then go to the university SSO."""
    state = secrets.token_urlsafe(16)
    request.session["sso_state"] = state
    request.session["sso_next"] = _safe_next(request, request.GET.get("next"))
    callback = request.build_absolute_uri(reverse("sso_callback"))
    return redirect(build_authorize_url(redirect_uri=callback, state=state))


def sso_callback_view(request):
    """SSO sends the user back here with a signed token."""
    expected_state = request.session.pop("sso_state", None)
    if not expected_state or request.GET.get("state") != expected_state:
        logger.warning("sso.login_failed reason=state_mismatch ip=%s", request.META.get("REMOTE_ADDR"))
        messages.error(request, "Sign-in expired or was tampered with. Please try again.")
        return redirect("item_list")
    try:
        claims = verify_token(request.GET.get("token", ""))
    except SSOError as exc:
        logger.warning("sso.login_failed reason=%s ip=%s", exc, request.META.get("REMOTE_ADDR"))
        messages.error(request, str(exc))
        return redirect("item_list")

    user = sync_user(claims)
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    logger.info("sso.login_success user=%s staff=%s", user.username, user.is_staff)
    messages.success(request, f"Signed in as {user.get_full_name() or user.username}.")
    return redirect(request.session.pop("sso_next", None) or "item_list")
