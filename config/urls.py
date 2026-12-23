from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path
from booking import views as v
urlpatterns = [
    path("admin/", admin.site.urls),
    path("admin-login/", v.admin_login, name="admin_login"),
    path("panel/", v.admin_panel, name="admin_panel"),
    path("panel/rooms/new/", v.admin_room_edit, name="admin_room_new"),
    path("panel/rooms/<int:pk>/edit/", v.admin_room_edit, name="admin_room_edit"),
    path("panel/rooms/<int:pk>/delete/", v.admin_room_delete, name="admin_room_delete"),
    path("panel/equipment/new/", v.admin_equipment_edit, name="admin_eq_new"),
    path("panel/equipment/<int:pk>/edit/", v.admin_equipment_edit, name="admin_eq_edit"),
    path("panel/equipment/<int:pk>/delete/", v.admin_equipment_delete, name="admin_eq_delete"),

    path("login/", auth.LoginView.as_view(), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("register/", v.register, name="register"),
    path("", v.catalog, name="catalog"),
    path("rooms/<int:pk>/", v.room, name="room"),
    path("bookings/", v.bookings, name="bookings"),
    path("bookings/new/", v.edit, name="new"),
    path("bookings/<int:pk>/edit/", v.edit, name="edit"),
    path("bookings/<int:pk>/cancel/", v.cancel, name="cancel"),
    path("stats/", v.stats, name="stats"),
]
