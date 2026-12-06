from django.contrib.auth import get_user_model

STAFF_ROLES = {"security", "admin"}


def sync_user(claims):
    """Create or update the local user from SSO identity claims.

    No password is stored (CON-1): the account can only sign in through SSO.
    The role from the university directory decides security/admin rights.
    """
    User = get_user_model()
    user, _ = User.objects.get_or_create(username=claims["username"])
    user.email = claims.get("email", "")
    user.first_name = claims.get("first_name", "")
    user.last_name = claims.get("last_name", "")
    role = claims.get("role", "student")
    user.is_staff = role in STAFF_ROLES
    user.is_superuser = role == "admin"
    user.set_unusable_password()
    user.save()
    return user
