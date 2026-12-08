"""Юнит-тесты граничных условий HabitValidator (гейб crapper: CRAP<10).

Валидатор вызывается как пользователь — через __call__ с dict attrs,
как это делает serializer.validate.
"""

import pytest
from rest_framework import serializers

from habits.models import Habit, Week
from habits.validators import HabitValidator
from users.models import User

START = "2025-03-30T15:30:00+03:00"


def useful(**overrides):
    """Минимально валидный attrs полезной привычки + переопределения."""
    attrs = {
        "time_needed": 90,
        "is_pleasant": False,
        "frequency": "m h * * *",
        "time": START,
        "reward": "Награда",
    }
    attrs.update(overrides)
    return attrs


@pytest.fixture
def validator():
    return HabitValidator()


@pytest.fixture
def pleasant_habit(db):
    user = User.objects.create(email="v@v.ru")
    return Habit.objects.create(user=user, place="p", action="a", is_pleasant=True, time_needed=30, is_public=True)


@pytest.fixture
def useful_habit(db):
    user = User.objects.create(email="v2@v.ru")
    return Habit.objects.create(
        user=user, place="p", action="a", is_pleasant=False, time_needed=30,
        frequency="m h * * *", reward="r", is_public=True
    )


# --- time_needed: граница 120 ---

def test_time_needed_over_limit_raises(validator):
    with pytest.raises(serializers.ValidationError):
        validator(useful(time_needed=121))


def test_time_needed_at_limit_passes(validator):
    validator(useful(time_needed=120))


# --- related_habit: только приятная ---

def test_related_habit_not_pleasant_raises(validator, useful_habit):
    with pytest.raises(serializers.ValidationError):
        validator(useful(reward=None, related_habit_id=useful_habit.pk))


def test_related_habit_pleasant_passes(validator, pleasant_habit):
    validator(useful(reward=None, related_habit_id=pleasant_habit.pk))


# --- reward + related habit ---

def test_reward_and_related_habit_together_raises(validator, pleasant_habit):
    with pytest.raises(serializers.ValidationError):
        validator(useful(related_habit_id=pleasant_habit.pk))


# --- pleasant habit ---

def test_pleasant_minimal_passes(validator):
    validator({"time_needed": 30, "is_pleasant": True})


@pytest.mark.parametrize(
    "extra",
    [
        {"reward": "r"},
        {"frequency": "m h * * *"},
        {"time": START},
        {"related_habit_id": 1},
    ],
    ids=["reward", "frequency", "time", "related"],
)
def test_pleasant_with_bonus_fields_raises(validator, extra, pleasant_habit):
    attrs = {"time_needed": 30, "is_pleasant": True}
    attrs.update(extra)
    if "related_habit_id" in extra:
        attrs["related_habit_id"] = pleasant_habit.pk
    with pytest.raises(serializers.ValidationError):
        validator(attrs)


def test_useful_without_reward_and_related_raises(validator):
    with pytest.raises(serializers.ValidationError):
        validator(useful(reward=None))


def test_useful_without_time_raises(validator):
    with pytest.raises(serializers.ValidationError):
        validator(useful(time=None))


def test_useful_without_frequency_raises(validator):
    with pytest.raises(serializers.ValidationError):
        validator(useful(frequency=None))


# --- end_time: все четыре нарушения + позитив ---

def test_multidaily_without_end_time_raises(validator):
    with pytest.raises(serializers.ValidationError):
        validator(useful(frequency="m h x * *"))


def test_end_time_without_multidaily_raises(validator):
    with pytest.raises(serializers.ValidationError):
        validator(useful(end_time="2025-03-30T18:00:00+03:00"))


def test_end_time_other_day_raises(validator):
    with pytest.raises(serializers.ValidationError):
        validator(useful(frequency="m h x * *", end_time="2025-03-31T18:00:00+03:00"))


def test_end_time_equal_to_start_raises(validator):
    with pytest.raises(serializers.ValidationError):
        validator(useful(frequency="m h x * *", end_time=START))


def test_end_time_before_start_raises(validator):
    with pytest.raises(serializers.ValidationError):
        validator(useful(frequency="m h x * *", end_time="2025-03-30T14:00:00+03:00"))


def test_multidaily_valid_end_time_passes(validator):
    validator(useful(frequency="m h x * *", end_time="2025-03-30T18:00:00+03:00"))


def test_no_frequency_skips_end_time_checks(validator):
    # частота отсутствует: проверки end_time пропускаются целиком
    validator({"time_needed": 30, "is_pleasant": True, "end_time": START})


# --- days_of_week ---

def test_days_frequency_without_days_raises(validator):
    with pytest.raises(serializers.ValidationError):
        validator(useful(frequency="m h d * 1-5", days_of_week=[]))


def test_days_frequency_with_days_passes(validator, db):
    week = Week.objects.create(day="Mon")
    validator(useful(frequency="m h d * 1-5", days_of_week=[week.pk]))


def test_days_without_days_frequency_raises(validator, db):
    week = Week.objects.create(day="Mon")
    with pytest.raises(serializers.ValidationError):
        validator(useful(days_of_week=[week.pk]))


def test_no_days_no_days_frequency_passes(validator):
    validator(useful(days_of_week=[]))
