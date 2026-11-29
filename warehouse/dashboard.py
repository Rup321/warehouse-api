"""Dashboard aggregation logic, kept out of views.py (SRP) so the view
stays a thin HTTP adapter over this module."""

from datetime import timedelta

from django.utils import timezone

from warehouse.models import DailyOccupancySnapshot, Pallet

TOTAL_STORAGE_LOCATIONS = 24


def current_stats() -> dict:
    occupied = Pallet.objects.count()
    return {
        "occupied": occupied,
        "free": TOTAL_STORAGE_LOCATIONS - occupied,
        "total": TOTAL_STORAGE_LOCATIONS,
    }


def build_history() -> list[dict]:
    """Last 7 days, oldest first. The 6 days before today come from seeded
    DailyOccupancySnapshot rows; today's entry is always the live count."""
    today = timezone.localdate()
    snapshots = {
        snap.date: snap
        for snap in DailyOccupancySnapshot.objects.filter(
            date__gte=today - timedelta(days=6), date__lt=today
        )
    }
    history = []
    for offset in range(6, 0, -1):
        day = today - timedelta(days=offset)
        snap = snapshots.get(day)
        if snap:
            history.append({"date": day, "occupied": snap.occupied_count, "free": snap.free_count})
        else:
            history.append({"date": day, "occupied": 0, "free": TOTAL_STORAGE_LOCATIONS})
    stats = current_stats()
    history.append({"date": today, "occupied": stats["occupied"], "free": stats["free"]})
    return history
