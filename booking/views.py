from datetime import datetime, time

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.contrib.auth import authenticate, login as auth_login

from .forms import BookingForm, PeriodForm, SearchForm
from .models import Booking, Equipment, Room


def visible(user):
    qs = Booking.objects.select_related("room", "user", "responsible").all()
    if user.is_staff:
        return qs
    return qs.filter(Q(user=user) | Q(responsible=user))


def _is_free(room, date, start, end, exclude_id=None):
    qs = Booking.objects.filter(
        room=room,
        date=date,
        status="active",
        start__lt=end,
        end__gt=start,
    )
    if exclude_id:
        qs = qs.exclude(pk=exclude_id)
    return not qs.exists()


def register(request):
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Регистрация выполнена.")
        return redirect("catalog")
    return render(request, "form.html", {"form": form, "title": "Регистрация"})


@login_required
def catalog(request):
    rooms = Room.objects.all()
    equipment = Equipment.objects.select_related("room").all()

    search = request.GET.get("q", "").strip()
    min_capacity = request.GET.get("min_capacity") or ""
    date_str = request.GET.get("date") or ""
    time_from = request.GET.get("time_from") or ""
    time_to = request.GET.get("time_to") or ""
    rtype = request.GET.get("type", "rooms")

    if search:
        rooms = rooms.filter(
            Q(name__icontains=search)
            | Q(location__icontains=search)
            | Q(equipment__name__icontains=search)
        ).distinct()
        equipment = equipment.filter(
            Q(name__icontains=search) | Q(category__icontains=search)
        )

    if min_capacity:
        try:
            rooms = rooms.filter(capacity__gte=int(min_capacity))
        except ValueError:
            pass

    if date_str and time_from and time_to:
        try:
            d = datetime.strptime(date_str, "%Y-%m-%d").date()
            tf = time.fromisoformat(time_from)
            tt = time.fromisoformat(time_to)
            busy_ids = Booking.objects.filter(
                date=d,
                status="active",
                start__lt=tt,
                end__gt=tf,
            ).values_list("room_id", flat=True)
            rooms = rooms.exclude(id__in=busy_ids)
        except ValueError:
            messages.error(request, "Некорректная дата или время.")

    return render(request, "catalog.html", {
        "rooms": rooms,
        "equipment": equipment,
        "type": rtype,
        "search": search,
        "min_capacity": min_capacity,
        "date": date_str,
        "time_from": time_from,
        "time_to": time_to,
    })


@login_required
def room(request, pk):
    room_obj = get_object_or_404(Room, pk=pk)
    bookings = (
        Booking.objects.filter(room=room_obj, status="active")
        .select_related("user")
        .order_by("date", "start")
    )
    return render(request, "room.html", {"room": room_obj, "bookings": bookings})


@login_required
def bookings(request):
    qs = visible(request.user).order_by("-date", "-start")
    return render(request, "bookings.html", {"bookings": qs})


@login_required
@transaction.atomic
def edit(request, pk=None):
    booking = get_object_or_404(Booking, pk=pk) if pk else None

    if booking and not (booking.user == request.user or request.user.is_staff):
        messages.error(request, "Нет прав на изменение этой брони.")
        return redirect("bookings")

    if request.method == "POST":
        form = BookingForm(request.POST, instance=booking)
        if form.is_valid():
            obj = form.save(commit=False)
            if not booking:
                obj.user = request.user
            if not obj.responsible:
                obj.responsible = request.user
            obj.status = "active"
            obj.save()
            messages.success(request, "Бронирование сохранено.")
            return redirect("bookings")
        else:
            messages.error(request, f"Ошибка формы: {form.errors.as_text()}")
    else:
        initial = {}
        room_id = request.GET.get("room")
        if room_id and not booking:
            initial["room"] = room_id
        form = BookingForm(instance=booking, initial=initial)

    return render(request, "form.html", {
        "form": form,
        "title": "Изменить бронь" if booking else "Новая бронь",
    })


@login_required
def cancel(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if not (booking.user == request.user or request.user.is_staff):
        messages.error(request, "Нет прав на отмену этой брони.")
        return redirect("bookings")
    if booking.status != "cancelled":
        booking.status = "cancelled"
        booking.save(update_fields=["status"])
        messages.success(request, "Бронирование отменено.")
    return redirect("bookings")


@staff_member_required
def stats(request):
    period_form = PeriodForm(request.GET or None)
    date_from = date_to = None

    if period_form.is_valid() and period_form.cleaned_data.get("date_from"):
        date_from = period_form.cleaned_data["date_from"]
        date_to = period_form.cleaned_data["date_to"]

    qs = Booking.objects.all()
    if date_from:
        qs = qs.filter(date__gte=date_from)
    if date_to:
        qs = qs.filter(date__lte=date_to)

    total = qs.count()
    cancelled = qs.filter(status="cancelled").count()
    cancel_rate = round((cancelled / total * 100), 2) if total else 0

    per_room = (
        qs.values("room__name")
        .annotate(
            total=Count("id"),
            cancelled=Count("id", filter=Q(status="cancelled")),
        )
        .order_by("-total")
    )

    return render(request, "stats.html", {
        "period_form": period_form,
        "total": total,
        "cancelled": cancelled,
        "cancel_rate": cancel_rate,
        "per_room": per_room,
    })
# ---------- отдельный вход для админа ----------
def admin_login(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_staff:
            auth_login(request, user)
            messages.success(request, "Вы вошли как администратор.")
            return redirect(request.POST.get("next") or "admin_panel")
        messages.error(request, "Неверный логин/пароль или нет прав администратора.")
    return render(request, "admin_login.html", {"next": request.GET.get("next", "")})


# ---------- панель ----------
@login_required
def admin_panel(request):
    if not request.user.is_staff:
        messages.error(request, "Доступ только для администратора.")
        return redirect("catalog")
    return render(request, "admin_panel.html", {
        "rooms": Room.objects.all(),
        "equipment": Equipment.objects.all(),
        "bookings": Booking.objects.select_related("room", "equipment", "user").order_by("-date", "-start")[:50],
    })


@login_required
def admin_room_edit(request, pk=None):
    if not request.user.is_staff:
        return redirect("catalog")
    room = get_object_or_404(Room, pk=pk) if pk else None
    if request.method == "POST":
        form = RoomForm(request.POST, instance=room)
        if form.is_valid():
            form.save()
            messages.success(request, "Аудитория сохранена.")
            return redirect("admin_panel")
    else:
        form = RoomForm(instance=room)
    return render(request, "form.html", {"form": form, "title": "Аудитория"})


@login_required
def admin_room_delete(request, pk):
    if not request.user.is_staff:
        return redirect("catalog")
    room = get_object_or_404(Room, pk=pk)
    room.delete()
    messages.success(request, "Аудитория удалена.")
    return redirect("admin_panel")


@login_required
def admin_equipment_edit(request, pk=None):
    if not request.user.is_staff:
        return redirect("catalog")
    eq = get_object_or_404(Equipment, pk=pk) if pk else None
    if request.method == "POST":
        form = EquipmentForm(request.POST, instance=eq)
        if form.is_valid():
            form.save()
            messages.success(request, "Оборудование сохранено.")
            return redirect("admin_panel")
    else:
        form = EquipmentForm(instance=eq)
    return render(request, "form.html", {"form": form, "title": "Оборудование"})


@login_required
def admin_equipment_delete(request, pk):
    if not request.user.is_staff:
        return redirect("catalog")
    eq = get_object_or_404(Equipment, pk=pk)
    eq.delete()
    messages.success(request, "Оборудование удалено.")
    return redirect("admin_panel")