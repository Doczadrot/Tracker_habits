"""Settings for local/CI test runs: no postgres, no redis, no external services.

Used via DJANGO_SETTINGS_MODULE=config.test_settings (set in pytest.ini).
Inherits everything from config.settings and overrides only the parts that
require running infrastructure.
"""

from config.settings import *  # noqa: F401,F403

SECRET_KEY = "test-secret-key"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

# Celery runs tasks inline instead of needing a broker/backend
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_BROKER_URL = "memory://"
CELERY_RESULT_BACKEND = "cache+memory://"

# Never send real mail from tests
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# No telegram token needed; tasks that use it are mocked in tests
TELEGRAM_BOT_TOKEN = "test-token"
