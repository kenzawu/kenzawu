from datetime import timedelta
from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone
from .models import Booking, Room

class Checks(TestCase):
    def setUp(self):
        self.u = User.objects.create_user("u", password="Pass12345!")
        self.other = User.objects.create_user("o", password="Pass12345!")
        self.room = Room.objects.create(name="101", capacity=20, location="A")
        self.client.force_login(self.u)
        self.day = timezone.localdate() + timedelta(days=1)

    def book(self, start="10:00", end="11:00", url="/bookings/new/"):
        return self.client.post(url, {"room": self.room.pk, "date": self.day, "start": start, "end": end, "responsible": self.u.pk})

    def test_1_catalog(self):
        self.assertContains(self.client.get("/"), "101")

    def test_2_create(self):
        self.book()
        self.assertEqual(Booking.objects.count(), 1)

    def test_3_overlap(self):
        self.book()
        self.assertContains(self.book("10:30", "11:30"), "уже забронирован")

    def test_4_cancel_and_recheck(self):
        self.book()
        first = Booking.objects.get()
        self.client.post(f"/bookings/{first.pk}/cancel/")
        self.book()
        self.book("12:00", "13:00")
        last = Booking.objects.latest("pk")
        self.assertContains(self.book("10:30", "11:30", f"/bookings/{last.pk}/edit/"), "уже забронирован")

    def test_5_rights(self):
        self.book()
        pk = Booking.objects.get().pk
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(f"/bookings/{pk}/cancel/").status_code, 404)
        self.assertEqual(self.client.get("/admin/booking/room/add/").status_code, 302)

    def test_6_bad_time(self):
        self.assertContains(self.book("12:00", "11:00"), "позже начала")
