from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import UserProfile
from warehouse.models import Location, Pallet, Shuttle


class WarehouseTestCase(APITestCase):
    def setUp(self):
        for col in "ABCDE":
            for row in range(1, 6):
                code = f"{col}{row}"
                Location.objects.create(code=code, col=col, row=row, is_transfer_point=code == "A1")
        Shuttle.objects.create(identifier="SHUTTLE-01", status=Shuttle.Status.IDLE, battery_percentage=90)

        self.admin = self._make_user("admin1", UserProfile.Role.ADMIN)
        self.auditor = self._make_user("auditor1", UserProfile.Role.AUDITOR)
        self.technician = self._make_user("tech1", UserProfile.Role.TECHNICIAN)

    def _make_user(self, username, role):
        user = User.objects.create_user(username=username, password="pass12345")
        UserProfile.objects.create(user=user, role=role)
        return user

    def _auth_as(self, user):
        self.client.force_authenticate(user=user)


class LoadUnloadTests(WarehouseTestCase):
    def test_technician_can_load_free_location(self):
        self._auth_as(self.technician)
        resp = self.client.post(
            reverse("pallet-load"),
            {"pallet_number": "P1", "barcode": "B1", "item_name": "Widget", "quantity": 10, "location_code": "B2"},
            format="json",
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data["location"]["status"], "OCCUPIED")
        self.assertTrue(Pallet.objects.filter(pallet_number="P1").exists())

    def test_load_into_occupied_location_conflicts(self):
        self._auth_as(self.technician)
        payload = {"pallet_number": "P1", "barcode": "B1", "item_name": "Widget", "quantity": 10, "location_code": "B2"}
        self.client.post(reverse("pallet-load"), payload, format="json")
        resp = self.client.post(
            reverse("pallet-load"),
            {**payload, "pallet_number": "P2"},
            format="json",
        )
        self.assertEqual(resp.status_code, 409)

    def test_load_into_transfer_point_rejected(self):
        self._auth_as(self.technician)
        resp = self.client.post(
            reverse("pallet-load"),
            {"pallet_number": "P1", "barcode": "B1", "item_name": "Widget", "quantity": 10, "location_code": "A1"},
            format="json",
        )
        self.assertEqual(resp.status_code, 400)

    def test_auditor_cannot_load(self):
        self._auth_as(self.auditor)
        resp = self.client.post(
            reverse("pallet-load"),
            {"pallet_number": "P1", "barcode": "B1", "item_name": "Widget", "quantity": 10, "location_code": "B2"},
            format="json",
        )
        self.assertEqual(resp.status_code, 403)

    def test_unload_free_location_conflicts(self):
        self._auth_as(self.technician)
        resp = self.client.post(reverse("pallet-unload"), {"location_code": "B2"}, format="json")
        self.assertEqual(resp.status_code, 409)

    def test_unload_success_removes_pallet(self):
        self._auth_as(self.technician)
        payload = {"pallet_number": "P1", "barcode": "B1", "item_name": "Widget", "quantity": 10, "location_code": "B2"}
        self.client.post(reverse("pallet-load"), payload, format="json")
        resp = self.client.post(reverse("pallet-unload"), {"location_code": "B2"}, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["location"]["status"], "FREE")
        self.assertFalse(Pallet.objects.filter(pallet_number="P1").exists())


class PermissionTests(WarehouseTestCase):
    def test_technician_cannot_view_dashboard(self):
        self._auth_as(self.technician)
        resp = self.client.get(reverse("dashboard-stats"))
        self.assertEqual(resp.status_code, 403)

    def test_auditor_can_view_dashboard(self):
        self._auth_as(self.auditor)
        resp = self.client.get(reverse("dashboard-stats"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["total"], 24)

    def test_anyone_authenticated_can_view_locations(self):
        for user in (self.admin, self.auditor, self.technician):
            self._auth_as(user)
            resp = self.client.get(reverse("location-list"))
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(len(resp.data), 25)

    def test_anonymous_is_rejected(self):
        resp = self.client.get(reverse("location-list"))
        self.assertEqual(resp.status_code, 401)
