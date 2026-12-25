"""seed_demo must work on any day of the year: BS months have 29–32 days."""

import datetime as dt
from unittest import mock

import pytest
from django.core.management import call_command

from apps.core.bs import BSMonth


@pytest.mark.django_db
def test_seed_demo_runs_after_a_29_day_month(settings):
    settings.DEBUG = True  # seed_demo refuses to run otherwise
    today = dt.date(2026, 12, 25)  # Poush 2083; the previous month, Mangsir, has 29 days
    assert BSMonth.of(today).previous().days == 29
    with mock.patch("apps.core.management.commands.seed_demo.timezone.localdate", return_value=today):
        call_command("seed_demo", verbosity=0)
