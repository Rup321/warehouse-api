"""Business logic for pallet operations, kept out of views (SRP/DIP):
views depend on this abstraction, not on ORM details directly.

Adding a new kind of pallet operation later (e.g. "relocate") means adding
a new PalletOperation subclass, not editing LoadPalletOperation/
UnloadPalletOperation or the views that call them (OCP).
"""

import abc

from django.db import transaction

from warehouse.models import Location, Pallet, PalletMovement


class OperationError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class PalletOperation(abc.ABC):
    def __init__(self, performed_by):
        self.performed_by = performed_by

    @abc.abstractmethod
    def execute(self) -> Location:
        """Run the operation inside a transaction and return the affected Location."""


def _locked_location(code: str) -> Location:
    try:
        return Location.objects.select_for_update().get(code=code)
    except Location.DoesNotExist as exc:
        raise OperationError(f"Unknown location '{code}'.", status_code=404) from exc


class LoadPalletOperation(PalletOperation):
    def __init__(self, performed_by, pallet_number, barcode, item_name, quantity, location_code):
        super().__init__(performed_by)
        self.pallet_number = pallet_number
        self.barcode = barcode
        self.item_name = item_name
        self.quantity = quantity
        self.location_code = location_code

    @transaction.atomic
    def execute(self) -> Location:
        location = _locked_location(self.location_code)
        if location.is_transfer_point:
            raise OperationError("A1 is the transfer point and cannot store a pallet.")
        if Pallet.objects.filter(location=location).exists():
            raise OperationError(f"Location {location.code} is already occupied.", status_code=409)
        if Pallet.objects.filter(pallet_number=self.pallet_number).exists():
            raise OperationError(
                f"Pallet {self.pallet_number} is already active in the warehouse.", status_code=409
            )
        pallet = Pallet.objects.create(
            location=location,
            pallet_number=self.pallet_number,
            barcode=self.barcode,
            item_name=self.item_name,
            quantity=self.quantity,
        )
        PalletMovement.objects.create(
            action=PalletMovement.Action.LOAD,
            pallet_number=pallet.pallet_number,
            barcode=pallet.barcode,
            item_name=pallet.item_name,
            quantity=pallet.quantity,
            location_code=location.code,
            performed_by=self.performed_by,
        )
        return location


class UnloadPalletOperation(PalletOperation):
    def __init__(self, performed_by, location_code):
        super().__init__(performed_by)
        self.location_code = location_code

    @transaction.atomic
    def execute(self) -> Location:
        location = _locked_location(self.location_code)
        if location.is_transfer_point:
            raise OperationError("A1 is the transfer point and never stores a pallet.")
        try:
            pallet = Pallet.objects.get(location=location)
        except Pallet.DoesNotExist as exc:
            raise OperationError(f"Location {location.code} is already free.", status_code=409) from exc
        PalletMovement.objects.create(
            action=PalletMovement.Action.UNLOAD,
            pallet_number=pallet.pallet_number,
            barcode=pallet.barcode,
            item_name=pallet.item_name,
            quantity=pallet.quantity,
            location_code=location.code,
            performed_by=self.performed_by,
        )
        pallet.delete()
        return location
