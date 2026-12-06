"""Interface to the university SSO (infrastructure layer).

The app only knows two things about SSO: where to send the user to sign in
(SSO_AUTHORIZE_URL) and how to verify the signed token it sends back
(SSO_SHARED_SECRET). Swapping the fake service for the real SDU SSO means
changing these settings and verify_token(), not the business code.
"""

from urllib.parse import urlencode

from django.conf import settings
from django.core import signing

TOKEN_SALT = "sdu-sso-token"
TOKEN_MAX_AGE = 120  # seconds


class SSOError(Exception):
    """The SSO response could not be trusted."""


def build_authorize_url(*, redirect_uri, state):
    return f"{settings.SSO_AUTHORIZE_URL}?{urlencode({'redirect_uri': redirect_uri, 'state': state})}"


def issue_token(claims):
    """Used by the SSO side to sign the identity it asserts."""
    return signing.dumps(claims, key=settings.SSO_SHARED_SECRET, salt=TOKEN_SALT)


def verify_token(token):
    """Return the identity claims, or raise SSOError if the token is forged or expired."""
    try:
        claims = signing.loads(
            token, key=settings.SSO_SHARED_SECRET, salt=TOKEN_SALT, max_age=TOKEN_MAX_AGE
        )
    except signing.BadSignature as exc:  # includes SignatureExpired
        raise SSOError("Invalid or expired sign-in token.") from exc
    if not claims.get("username"):
        raise SSOError("Sign-in token has no username.")
    return claims
