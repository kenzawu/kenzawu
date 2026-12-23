from django.contrib import admin
from .models import Booking, BookingHistory, Equipment, Room


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ("name", "capacity", "location")


@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = ("inventory_no", "name", "category", "condition", "room")
    list_filter = ("category", "condition")
    search_fields = ("name", "inventory_no")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("room", "equipment", "date", "start", "end", "user", "status")
    list_filter = ("status", "date")
    search_fields = ("room__name", "user__username")


@admin.register(BookingHistory)
class BookingHistoryAdmin(admin.ModelAdmin):
    list_display = ("booking", "changed_by", "action", "changed_at")