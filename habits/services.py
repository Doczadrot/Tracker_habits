import json
from datetime import datetime

from django_celery_beat.models import CrontabSchedule, PeriodicTask

from habits.models import Habit


def _as_datetime(value) -> datetime:
    """Принимает ISO-строку или готовый datetime (при PATCH поле приходит из instance)."""
    return value if isinstance(value, datetime) else datetime.fromisoformat(value)


def create_replacements(habit: Habit) -> dict[str, str | list[str]]:
    """Создает словарь замен."""
    m = _as_datetime(habit.time).time().minute
    h = x = _as_datetime(habit.time).time().hour
    y = _as_datetime(habit.end_time).time().hour if habit.end_time else 0
    z = (x + y) // 2
    d = ",".join([day.day for day in habit.days_of_week.all()]) if habit.days_of_week else "d"
    return {"m": str(m), "x": str(x), "y": str(y), "z": str(z), "h": str(h), "d": d}


def make_replacements(text: str, replacements: dict) -> str:
    """Заменяет переменные в тексте на корректные значения."""
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text


def create_schedule(crontab: str) -> CrontabSchedule:
    """Создает расписание для отправки напоминаний."""
    minute, hour, day_of_month, month_of_year, day_of_week = crontab.split()
    schedule, created = CrontabSchedule.objects.get_or_create(
        minute=minute,
        hour=hour,
        day_of_week=day_of_week,
        day_of_month=day_of_month,
        month_of_year=month_of_year,
    )
    return schedule


def create_task(schedule: CrontabSchedule, habit: Habit) -> None:
    """Создает периодическую задачу для отправки напоминаний."""
    PeriodicTask.objects.create(
        crontab=schedule,
        name=f"Отправка напоминания {habit.pk}",
        task="habits.tasks.send_message",
        args=json.dumps([habit.pk])
    )
