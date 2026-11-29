from django.conf import settings
from django.db import models


class Location(models.Model):
    """One cell of the 5x5 floor. `code` doubles as the primary key (e.g. "B2").

    A1 is the transfer point (is_transfer_point=True) and never holds a
    Pallet; the other 24 rows are storage locations.
    """

    code = models.CharField(max_length=2, primary_key=True)
    col = models.CharField(max_length=1)  # "A".."E"
    row = models.PositiveSmallIntegerField()  # 1..5
    is_transfer_point = models.BooleanField(default=False)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return self.code


class Pallet(models.Model):
    """A pallet currently in warehouse stock. Rows only exist while the
    pallet is stored; unloading deletes the row (the pallet "leaves
    warehouse stock" per the brief) after writing a PalletMovement record.

    `pallet_number` is unique here (not globally unique across all time)
    because only *active* pallets are rows in this table - a pallet number
    can be reused once its previous row has been unloaded/deleted.
    """

    location = models.OneToOneField(Location, on_delete=models.CASCADE, related_name="pallet")
    pallet_number = models.CharField(max_length=64, unique=True)
    barcode = models.CharField(max_length=64)
    item_name = models.CharField(max_length=128)
    quantity = models.PositiveIntegerField()
    loaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.pallet_number} @ {self.location_id}"


class PalletMovement(models.Model):
    """Audit trail of every load/unload, independent of current Pallet rows,
    so auditors can inspect history even after a pallet has left stock."""

    class Action(models.TextChoices):
        LOAD = "LOAD", "Load"
        UNLOAD = "UNLOAD", "Unload"

    action = models.CharField(max_length=10, choices=Action.choices)
    pallet_number = models.CharField(max_length=64)
    barcode = models.CharField(max_length=64)
    item_name = models.CharField(max_length=128)
    quantity = models.PositiveIntegerField()
    location_code = models.CharField(max_length=2)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="pallet_movements"
    )
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-timestamp"]

    def __str__(self):
        return f"{self.action} {self.pallet_number} @ {self.location_code}"


class Shuttle(models.Model):
    """The single shuttle's identifier/status/battery, as stored values -
    no hardware communication or battery simulation, per the brief."""

    class Status(models.TextChoices):
        IDLE = "IDLE", "Idle"
        BUSY = "BUSY", "Busy"
        CHARGING = "CHARGING", "Charging"
        ERROR = "ERROR", "Error"

    identifier = models.CharField(max_length=32, unique=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.IDLE)
    battery_percentage = models.PositiveSmallIntegerField(default=100)

    def __str__(self):
        return self.identifier


class DailyOccupancySnapshot(models.Model):
    """Reproducible seeded history for the auditor dashboard's 7-day chart.
    Today's bar is NOT read from here - it's computed live from current
    Pallet rows (see warehouse.dashboard.build_history)."""

    date = models.DateField(unique=True)
    occupied_count = models.PositiveSmallIntegerField()
    free_count = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["date"]

    def __str__(self):
        return f"{self.date}: {self.occupied_count} occupied / {self.free_count} free"
