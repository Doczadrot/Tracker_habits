"""Тесты настройки расписания Celery Beat при создании/обновлении привычки.

Закрывают ветки HabitMixin._setup_habit_schedule (CRAP 10.4 -> гейт <10):
пользователь с tg_chat_id, ветка update с удалением старой задачи и ветка
PeriodicTask.DoesNotExist.
"""

from unittest.mock import patch

from django.urls import reverse
from django_celery_beat.models import CrontabSchedule, PeriodicTask
from rest_framework import status
from rest_framework.test import APITestCase

from habits.models import Habit
from users.models import User

BASE_HABIT = {
    "place": "Место",
    "time": "2025-03-30T15:30:00+03:00",
    "action": "Действие",
    "is_pleasant": False,
    "frequency": "m h * * *",
    "reward": "Награда",
    "time_needed": 90,
    "is_public": True,
}


class HabitScheduleSetupTestCase(APITestCase):
    def setUp(self):
        self.user = User.objects.create(email="tg@user.ru", tg_chat_id="123456789")
        self.client.force_authenticate(user=self.user)

    def test_create_with_telegram_user_creates_periodic_task(self):
        """Создание привычки у tg-пользователя ставит PeriodicTask."""
        with patch("habits.task.send_message.delay") as mock_delay:
            response = self.client.post(reverse("habits:habit-create"), BASE_HABIT, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        habit = Habit.objects.get()
        task = PeriodicTask.objects.get(name=f"Отправка напоминания {habit.pk}")
        self.assertTrue(task.enabled)
        self.assertIn(str(habit.pk), task.args)
        mock_delay.assert_not_called()  # eager-вызов здесь не ожидается — задача только поставлена

    def test_create_for_pleasant_habit_skips_schedule(self):
        """Приятная привычка не получает расписание."""
        data = {"place": "Место", "action": "Приятное", "is_pleasant": True, "time_needed": 30, "is_public": False}
        response = self.client.post(reverse("habits:habit-create"), data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(PeriodicTask.objects.count(), 0)

    def test_update_replaces_existing_task(self):
        """PATCH отключает и удаляет старую задачу и создаёт новую."""
        habit = Habit.objects.create(user=self.user, **BASE_HABIT)
        old_crontab = CrontabSchedule.objects.create(minute="0", hour="12")
        old_task = PeriodicTask.objects.create(
            name=f"Отправка напоминания {habit.pk}", task="habits.tasks.send_message", crontab=old_crontab
        )
        response = self.client.patch(
            reverse("habits:habit-update", args=(habit.pk,)), {"place": "Новое место"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(PeriodicTask.objects.filter(pk=old_task.pk).exists())
        new_task = PeriodicTask.objects.get(name=f"Отправка напоминания {habit.pk}")
        self.assertTrue(new_task.enabled)

    def test_update_without_existing_task_does_not_crash(self):
        """PATCH без старой задачи проходит ветку PeriodicTask.DoesNotExist."""
        habit = Habit.objects.create(user=self.user, **BASE_HABIT)
        self.assertEqual(PeriodicTask.objects.count(), 0)  # создана через ORM, не через API
        response = self.client.patch(
            reverse("habits:habit-update", args=(habit.pk,)), {"place": "Новое место"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(PeriodicTask.objects.filter(name=f"Отправка напоминания {habit.pk}").exists())
