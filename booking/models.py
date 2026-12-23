from django.conf import settings
from django.db import models


class Room(models.Model):
    name = models.CharField("Название", max_length=100)
    capacity = models.PositiveIntegerField("Вместимость")
    location = models.CharField("Расположение", max_length=200)

    def __str__(self):
        return f"{self.name} ({self.capacity} мест)"


class Equipment(models.Model):
    name = models.CharField("Название", max_length=150)
    category = models.CharField("Категория", max_length=100)
    room = models.ForeignKey(
        Room,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="equipment",
        verbose_name="Аудитория",
    )
    inventory_no = models.CharField(
        "Инв. номер",
        max_length=32,
        unique=True,
        blank=True,
        null=True,
    )
    condition = models.CharField(
        "Состояние",
        max_length=32,
        default="good",
    )

    def __str__(self):
        return f"{self.name} ({self.inventory_no or 'без номера'})"


class Booking(models.Model):
    STATUS_CHOICES = [
        ("active", "Активно"),
        ("cancelled", "Отменено"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bookings",
        verbose_name="Пользователь",
    )
    responsible = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="responsible_bookings",
        verbose_name="Ответственный",
    )
    room = models.ForeignKey(
        Room,
        on_delete=models.CASCADE,
        related_name="bookings",
        verbose_name="Аудитория",
    )
    equipment = models.ForeignKey(
        Equipment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bookings",
        verbose_name="Оборудование",
    )
    date = models.DateField("Дата")
    start = models.TimeField("Начало")
    end = models.TimeField("Окончание")
    status = models.CharField(
        "Статус",
        max_length=20,
        choices=STATUS_CHOICES,
        default="active",
    )
    created_at = models.DateTimeField("Создано", auto_now_add=True)

    class Meta:
        ordering = ["-date", "-start"]

    def __str__(self):
        return f"{self.room} — {self.date} {self.start}–{self.end}"


class BookingHistory(models.Model):
    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name="history",
    )
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )
    action = models.CharField(max_length=30)
    changed_at = models.DateTimeField(auto_now_add=True)