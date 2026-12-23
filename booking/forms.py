from django import forms
from django.contrib.auth import get_user_model

from .models import Booking, Room, Equipment

User = get_user_model()


class BookingForm(forms.ModelForm):
    room = forms.ModelChoiceField(
        queryset=Room.objects.all(),
        required=True,
        label="Аудитория",
    )
    equipment = forms.ModelChoiceField(
        queryset=Equipment.objects.all(),
        required=False,
        label="Оборудование",
    )
    date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        input_formats=["%Y-%m-%d"],
        label="Дата",
    )
    start = forms.TimeField(
        widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
        input_formats=["%H:%M", "%H:%M:%S"],
        label="Начало",
    )
    end = forms.TimeField(
        widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
        input_formats=["%H:%M", "%H:%M:%S"],
        label="Окончание",
    )
    responsible = forms.ModelChoiceField(
        queryset=User.objects.all(),
        required=False,
        label="Ответственный",
    )

    class Meta:
        model = Booking
        fields = ["room", "equipment", "date", "start", "end", "responsible"]

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start")
        end = cleaned.get("end")
        date = cleaned.get("date")
        room = cleaned.get("room")

        if not room:
            raise forms.ValidationError("Аудитория обязательна для выбора.")

        if start and end and end <= start:
            raise forms.ValidationError("Время окончания должно быть позже начала.")

        if date and room and start and end:
            conflict = Booking.objects.filter(
                room=room,
                date=date,
                status="active",
                start__lt=end,
                end__gt=start,
            )
            if self.instance and self.instance.pk:
                conflict = conflict.exclude(pk=self.instance.pk)
            if conflict.exists():
                raise forms.ValidationError("Аудитория занята на выбранный интервал.")

        return cleaned


class PeriodForm(forms.Form):
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
        label="С",
    )
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
        label="По",
    )


class SearchForm(forms.Form):
    q = forms.CharField(required=False, label="Поиск")


class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = "__all__"


class EquipmentForm(forms.ModelForm):
    class Meta:
        model = Equipment
        fields = "__all__"