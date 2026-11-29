from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAuditorOrAdmin, IsTechnicianOrAdmin
from warehouse.dashboard import build_history, current_stats
from warehouse.models import Location, PalletMovement, Shuttle
from warehouse.serializers import (
    DailyOccupancySerializer,
    LoadPalletRequestSerializer,
    LocationSerializer,
    MovementSerializer,
    ShuttleSerializer,
    UnloadPalletRequestSerializer,
)
from warehouse.services import LoadPalletOperation, OperationError, UnloadPalletOperation


class LocationListView(generics.ListAPIView):
    """All 25 locations as a plain array (not paginated) - the map renders
    the whole grid at once, so there's nothing to page through."""

    serializer_class = LocationSerializer
    queryset = Location.objects.select_related("pallet").order_by("code")
    pagination_class = None


class LocationDetailView(generics.RetrieveAPIView):
    serializer_class = LocationSerializer
    queryset = Location.objects.select_related("pallet")
    lookup_field = "code"


class LoadPalletView(APIView):
    permission_classes = [IsTechnicianOrAdmin]

    def post(self, request):
        serializer = LoadPalletRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        operation = LoadPalletOperation(performed_by=request.user, **serializer.validated_data)
        try:
            location = operation.execute()
        except OperationError as exc:
            return Response({"detail": exc.message}, status=exc.status_code)
        return Response({"location": LocationSerializer(location).data}, status=status.HTTP_201_CREATED)


class UnloadPalletView(APIView):
    permission_classes = [IsTechnicianOrAdmin]

    def post(self, request):
        serializer = UnloadPalletRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        operation = UnloadPalletOperation(performed_by=request.user, **serializer.validated_data)
        try:
            location = operation.execute()
        except OperationError as exc:
            return Response({"detail": exc.message}, status=exc.status_code)
        return Response({"location": LocationSerializer(location).data})


class ShuttleView(APIView):
    def get(self, request):
        shuttle = Shuttle.objects.first()
        if shuttle is None:
            return Response({"detail": "No shuttle configured."}, status=status.HTTP_404_NOT_FOUND)
        return Response(ShuttleSerializer(shuttle).data)


class DashboardStatsView(APIView):
    permission_classes = [IsAuditorOrAdmin]

    def get(self, request):
        return Response(current_stats())


class DashboardHistoryView(APIView):
    permission_classes = [IsAuditorOrAdmin]

    def get(self, request):
        return Response(DailyOccupancySerializer(build_history(), many=True).data)


class DashboardMovementsView(generics.ListAPIView):
    permission_classes = [IsAuditorOrAdmin]
    serializer_class = MovementSerializer
    queryset = PalletMovement.objects.order_by("-timestamp")
