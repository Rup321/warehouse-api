from django.contrib import admin

from warehouse.models import DailyOccupancySnapshot, Location, Pallet, PalletMovement, Shuttle

admin.site.register(Location)
admin.site.register(Pallet)
admin.site.register(PalletMovement)
admin.site.register(Shuttle)
admin.site.register(DailyOccupancySnapshot)
