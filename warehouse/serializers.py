from rest_framework import serializers

from warehouse.models import Location, Pallet, PalletMovement, Shuttle


class PalletSerializer(serializers.ModelSerializer):
    class Meta:
        model = Pallet
        fields = ["pallet_number", "barcode", "item_name", "quantity"]


class LocationSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()
    pallet = serializers.SerializerMethodField()

    class Meta:
        model = Location
        fields = ["code", "row", "col", "is_transfer_point", "status", "pallet"]

    def get_status(self, obj) -> str:
        return "OCCUPIED" if getattr(obj, "pallet", None) else "FREE"

    def get_pallet(self, obj):
        pallet = getattr(obj, "pallet", None)
        return PalletSerializer(pallet).data if pallet else None


class LoadPalletRequestSerializer(serializers.Serializer):
    pallet_number = serializers.CharField(max_length=64, allow_blank=False)
    barcode = serializers.CharField(max_length=64, allow_blank=False)
    item_name = serializers.CharField(max_length=128, allow_blank=False)
    quantity = serializers.IntegerField(min_value=1, max_value=100000)
    location_code = serializers.CharField(max_length=2, allow_blank=False)


class UnloadPalletRequestSerializer(serializers.Serializer):
    location_code = serializers.CharField(max_length=2, allow_blank=False)


class ShuttleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shuttle
        fields = ["identifier", "status", "battery_percentage"]


class DailyOccupancySerializer(serializers.Serializer):
    date = serializers.DateField(format="%Y-%m-%d")
    occupied = serializers.IntegerField()
    free = serializers.IntegerField()


class MovementSerializer(serializers.ModelSerializer):
    performed_by = serializers.SerializerMethodField()

    class Meta:
        model = PalletMovement
        fields = [
            "id", "action", "pallet_number", "barcode", "item_name",
            "quantity", "location_code", "performed_by", "timestamp",
        ]

    def get_performed_by(self, obj):
        return obj.performed_by.username if obj.performed_by else None
