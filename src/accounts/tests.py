from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .sso_client import issue_token

DEMO_PASSWORD = "sdu12345"  # demo-only password of the fake SSO


class FakeSSOFlowTests(TestCase):
    def sign_in(self, login, password=DEMO_PASSWORD, next_url="/claims/mine/"):
        # 1. App sends the browser to the SSO service.
        start = self.client.get(reverse("login"), {"next": next_url})
        authorize = urlparse(start["Location"])
        self.assertEqual(authorize.path, "/sso/authorize/")
        params = {k: v[0] for k, v in parse_qs(authorize.query).items()}
        # 2. User enters the university login and password; SSO redirects back with a token.
        back = self.client.post(authorize.path, {**params, "login": login, "password": password})
        if back.status_code != 302:
            return back
        # 3. App verifies the token and signs the user in.
        return self.client.get(back["Location"])

    def test_student_signs_in_without_password(self):
        response = self.sign_in("210103001")  # university ID
        self.assertRedirects(response, "/claims/mine/", fetch_redirect_response=False)
        user = get_user_model().objects.get(username="student1")
        self.assertFalse(user.has_usable_password())
        self.assertFalse(user.is_staff)

    def test_security_role_becomes_staff(self):
        self.sign_in("security1")  # username works too
        self.assertTrue(get_user_model().objects.get(username="security1").is_staff)

    def test_wrong_password_is_rejected(self):
        response = self.sign_in("student1", password="wrong")
        self.assertContains(response, "Invalid university login or password")
        self.assertFalse(get_user_model().objects.exists())

    def test_forged_token_is_rejected(self):
        start = self.client.get(reverse("login"))
        state = parse_qs(urlparse(start["Location"]).query)["state"][0]
        self.client.get(reverse("sso_callback"), {"state": state, "token": "forged"})
        self.assertFalse(get_user_model().objects.exists())

    def test_wrong_state_is_rejected(self):
        self.client.get(reverse("login"))
        token = issue_token({"username": "mallory", "role": "admin"})
        self.client.get(reverse("sso_callback"), {"state": "other", "token": token})
        self.assertFalse(get_user_model().objects.exists())

    def test_sso_refuses_foreign_redirect(self):
        response = self.client.get("/sso/authorize/", {"redirect_uri": "https://evil.example/cb", "state": "x"})
        self.assertEqual(response.status_code, 400)

    def test_no_signup_and_admin_login_goes_to_sso(self):
        self.assertEqual(self.client.get("/signup/").status_code, 404)
        self.assertEqual(urlparse(self.client.get("/admin/login/")["Location"]).path, "/sso/authorize/")
