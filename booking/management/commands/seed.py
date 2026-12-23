from django.core.management.base import BaseCommand
from booking.models import Equipment, Room


class Command(BaseCommand):
    help = "Добавить тестовые аудитории и оборудование"

    def handle(self, *args, **options):
        # Аудитории
        if not Room.objects.exists():
            Room.objects.create(name="101", capacity=30, location="Корпус А, 1 этаж")
            Room.objects.create(name="205", capacity=15, location="Корпус А, 2 этаж")
            self.stdout.write(self.style.SUCCESS("Созданы аудитории 101 и 205"))

        rooms = list(Room.objects.all())
        room1 = rooms[0] if rooms else None
        room2 = rooms[1] if len(rooms) > 1 else room1

        # Смотрим, какие поля реально есть у модели Equipment
        field_names = {f.name for f in Equipment._meta.get_fields()}
        self.stdout.write(f"Поля Equipment: {sorted(field_names)}")

        items = [
            {"name": "Ноутбук Dell Latitude", "category": "Компьютеры", "room": room1},
            {"name": "Проектор Epson EB-X51", "category": "Проектор", "room": room1},
            {"name": "Микрофон Sony ECM", "category": "Аудио", "room": room2},
            {"name": "Колонка JBL EON", "category": "Аудио", "room": room2},
            {"name": "Интерактивная доска SMART", "category": "Доска", "room": room1},
            {"name": "МФУ HP LaserJet", "category": "Печать", "room": None},
            {"name": "Камера Logitech Brio", "category": "Видео", "room": room2},
            {"name": "Веб-камера Logitech C920", "category": "Видео", "room": None},
            {"name": "Документ-камера AverVision", "category": "Видео", "room": room2},
            {"name": "Стенд зарядки ноутбуков", "category": "Компьютеры", "room": room1},
        ]

        created = 0
        for i, raw in enumerate(items, start=1):
            data = {}
            for k, v in raw.items():
                if k in field_names:
                    data[k] = v

            # Подставляем инвентарный номер / состояние, если такие поля есть
            if "inventory_no" in field_names:
                data["inventory_no"] = f"INV-{i:03d}"
            elif "inventory" in field_names:
                data["inventory"] = f"INV-{i:03d}"
            elif "number" in field_names:
                data["number"] = f"INV-{i:03d}"

            if "condition" in field_names and "condition" not in data:
                data["condition"] = "good"
            elif "status" in field_names and "status" not in data:
                data["status"] = "good"

            try:
                Equipment.objects.create(**data)
                created += 1
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Пропуск {raw['name']}: {e}"))

        self.stdout.write(self.style.SUCCESS(f"Добавлено оборудования: {created}"))