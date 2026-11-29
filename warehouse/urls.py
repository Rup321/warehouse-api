from django.urls import path

from warehouse.views import (
    DashboardHistoryView,
    DashboardMovementsView,
    DashboardStatsView,
    LoadPalletView,
    LocationDetailView,
    LocationListView,
    ShuttleView,
    UnloadPalletView,
)

urlpatterns = [
    path("locations/", LocationListView.as_view(), name="location-list"),
    path("locations/<str:code>/", LocationDetailView.as_view(), name="location-detail"),
    path("pallets/load/", LoadPalletView.as_view(), name="pallet-load"),
    path("pallets/unload/", UnloadPalletView.as_view(), name="pallet-unload"),
    path("shuttle/", ShuttleView.as_view(), name="shuttle"),
    path("dashboard/stats/", DashboardStatsView.as_view(), name="dashboard-stats"),
    path("dashboard/history/", DashboardHistoryView.as_view(), name="dashboard-history"),
    path("dashboard/movements/", DashboardMovementsView.as_view(), name="dashboard-movements"),
]
