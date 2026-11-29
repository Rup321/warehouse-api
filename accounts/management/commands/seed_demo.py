"""Idempotent demo/evaluation seeding.

Safe to run repeatedly: uses get_or_create/update_or_create throughout, so
re-running never duplicates demo accounts and never touches unrelated
("non-demo") data. For a destructive full reset, use `reset_demo` instead
(separate, explicit, guarded command).
"""

import os
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import UserProfile
from warehouse.models import DailyOccupancySnapshot, Location, Pallet, Shuttle

DEV_FALLBACK_PASSWORD = "DevPassword123!"

DEMO_ACCOUNTS = [
    ("EVAL_ADMIN_USERNAME", "EVAL_ADMIN_PASSWORD", "demo_admin", UserProfile.Role.ADMIN),
    ("EVAL_AUDITOR_USERNAME", "EVAL_AUDITOR_PASSWORD", "demo_auditor", UserProfile.Role.AUDITOR),
    ("EVAL_TECHNICIAN_USERNAME", "EVAL_TECHNICIAN_PASSWORD", "demo_technician", UserProfile.Role.TECHNICIAN),
]

# Deterministic synthetic stock: 10 of the 24 storage locations start occupied.
SEED_PALLETS = [
    ("PAL-1001", "BC100100011", "Widget Assembly A", 120, "B1"),
    ("PAL-1002", "BC100100022", "Steel Bracket Set", 60, "B3"),
    ("PAL-1003", "BC100100033", "Gasket Kit", 300, "C1"),
    ("PAL-1004", "BC100100044", "Hydraulic Hose", 45, "C4"),
    ("PAL-1005", "BC100100055", "Ball Bearing Pack", 500, "D2"),
    ("PAL-1006", "BC100100066", "Pallet Wrap Rolls", 80, "D5"),
    ("PAL-1007", "BC100100077", "Safety Gloves Box", 200, "E1"),
    ("PAL-1008", "BC100100088", "Hex Bolt Carton", 150, "E3"),
    ("PAL-1009", "BC100100099", "Conveyor Belt Spool", 12, "A3"),
    ("PAL-1010", "BC100100100", "Packing Foam Sheets", 90, "A5"),
]

# Deterministic 6-day occupancy history (today's value is always computed live).
SEED_HISTORY_OCCUPIED = [7, 8, 9, 8, 9, 10]  # oldest -> most recent of the 6 prior days


class Command(BaseCommand):
    help = "Seed demo users, warehouse locations/pallets/shuttle, and sample occupancy history (idempotent)."

    @transaction.atomic
    def handle(self, *args, **options):
        self._seed_users()
        self._seed_locations()
        self._seed_pallets()
        self._seed_shuttle()
        self._seed_history()
        self.stdout.write(self.style.SUCCESS("Demo data seeded."))

    def _seed_users(self):
        for username_var, password_var, default_username, role in DEMO_ACCOUNTS:
            username = os.environ.get(username_var) or default_username
            password = os.environ.get(password_var) or DEV_FALLBACK_PASSWORD
            user, created = User.objects.get_or_create(username=username)
            user.set_password(password)
            user.is_active = True
            user.save()
            UserProfile.objects.update_or_create(user=user, defaults={"role": role})
            action = "created" if created else "updated"
            self.stdout.write(f"  {action} user '{username}' as {role}")

    def _seed_locations(self):
        for col in "ABCDE":
            for row in range(1, 6):
                code = f"{col}{row}"
                Location.objects.get_or_create(
                    code=code,
                    defaults={"col": col, "row": row, "is_transfer_point": code == "A1"},
                )

    def _seed_pallets(self):
        for pallet_number, barcode, item_name, quantity, location_code in SEED_PALLETS:
            location = Location.objects.get(code=location_code)
            Pallet.objects.get_or_create(
                location=location,
                defaults={
                    "pallet_number": pallet_number,
                    "barcode": barcode,
                    "item_name": item_name,
                    "quantity": quantity,
                },
            )

    def _seed_shuttle(self):
        Shuttle.objects.get_or_create(
            identifier="SHUTTLE-01",
            defaults={"status": Shuttle.Status.IDLE, "battery_percentage": 87},
        )

    def _seed_history(self):
        today = timezone.localdate()
        for offset, occupied in zip(range(6, 0, -1), SEED_HISTORY_OCCUPIED):
            day = today - timedelta(days=offset)
            DailyOccupancySnapshot.objects.update_or_create(
                date=day,
                defaults={"occupied_count": occupied, "free_count": 24 - occupied},
            )
