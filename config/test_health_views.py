import json

from django.db import connection
from django.test import RequestFactory, TestCase

from config.health_views import detailed_health_check, health_check


def _json(response):
    return json.loads(response.content.decode("utf-8"))


class HealthCheckTest(TestCase):
    def test_simple_health_returns_ok(self):
        response = health_check(RequestFactory().get("/health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(_json(response)["status"], "ok")


class DetailedHealthCheckTest(TestCase):
    def test_database_ok_on_live_connection(self):
        payload = _json(detailed_health_check(RequestFactory().get("/health/detailed")))
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["database"], "ok")

    def test_database_error_is_reported_not_raised(self):
        original = connection.cursor

        def boom():
            raise RuntimeError("db down")

        connection.cursor = boom
        try:
            response = detailed_health_check(RequestFactory().get("/health/detailed"))
        finally:
            connection.cursor = original
        payload = _json(response)
        self.assertEqual(payload["status"], "error")
        self.assertIn("db down", payload["database"])
