"""Destructive full reset of warehouse/demo data - NOT run as part of
normal setup. Must be explicitly invoked with --yes-i-am-sure, and is
intended only for an explicitly selected evaluation database (e.g. a
throwaway SQLITE_PATH), never a shared/production one."""

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from warehouse.models import DailyOccupancySnapshot, Location, Pallet, PalletMovement, Shuttle


class Command(BaseCommand):
    help = "DESTRUCTIVE: wipe warehouse data and re-seed from scratch. Requires --yes-i-am-sure."

    def add_arguments(self, parser):
        parser.add_argument("--yes-i-am-sure", action="store_true", dest="confirmed")

    @transaction.atomic
    def handle(self, *args, **options):
        if not options["confirmed"]:
            raise CommandError(
                "Refusing to run without --yes-i-am-sure. This wipes all warehouse data "
                "(pallets, movements, shuttle, locations, history) in the database at SQLITE_PATH. "
                "Only run this against an evaluation database you intend to discard."
            )
        PalletMovement.objects.all().delete()
        Pallet.objects.all().delete()
        Location.objects.all().delete()
        Shuttle.objects.all().delete()
        DailyOccupancySnapshot.objects.all().delete()
        call_command("seed_demo")
        self.stdout.write(self.style.SUCCESS("Warehouse data wiped and re-seeded."))
