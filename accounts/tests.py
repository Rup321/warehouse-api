from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import UserProfile


class AuthTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="admin1", password="pass12345")
        UserProfile.objects.create(user=self.admin, role=UserProfile.Role.ADMIN)
        self.technician = User.objects.create_user(username="tech1", password="pass12345")
        UserProfile.objects.create(user=self.technician, role=UserProfile.Role.TECHNICIAN)

    def test_login_success_returns_tokens_and_role(self):
        resp = self.client.post(
            reverse("auth-login"), {"username": "admin1", "password": "pass12345"}, format="json"
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("access", resp.data)
        self.assertIn("refresh", resp.data)
        self.assertEqual(resp.data["user"]["role"], "ADMIN")

    def test_login_bad_password_rejected(self):
        resp = self.client.post(
            reverse("auth-login"), {"username": "admin1", "password": "wrong"}, format="json"
        )
        self.assertEqual(resp.status_code, 401)

    def test_me_requires_auth(self):
        resp = self.client.get(reverse("auth-me"))
        self.assertEqual(resp.status_code, 401)

    def test_me_returns_current_user(self):
        self.client.force_authenticate(user=self.admin)
        resp = self.client.get(reverse("auth-me"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["username"], "admin1")


class UserManagementTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="admin1", password="pass12345")
        UserProfile.objects.create(user=self.admin, role=UserProfile.Role.ADMIN)
        self.technician = User.objects.create_user(username="tech1", password="pass12345")
        UserProfile.objects.create(user=self.technician, role=UserProfile.Role.TECHNICIAN)

    def test_technician_cannot_manage_users(self):
        self.client.force_authenticate(user=self.technician)
        resp = self.client.get(reverse("user-list"))
        self.assertEqual(resp.status_code, 403)

    def test_admin_can_create_user(self):
        self.client.force_authenticate(user=self.admin)
        resp = self.client.post(
            reverse("user-list"),
            {"username": "newauditor", "password": "pass12345", "role": "AUDITOR"},
            format="json",
        )
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(User.objects.filter(username="newauditor").exists())

    def test_admin_deactivate_is_soft_delete(self):
        self.client.force_authenticate(user=self.admin)
        resp = self.client.delete(reverse("user-detail", args=[self.technician.id]))
        self.assertEqual(resp.status_code, 204)
        self.technician.refresh_from_db()
        self.assertFalse(self.technician.is_active)
