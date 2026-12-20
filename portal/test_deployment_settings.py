"""Settings for the online QA copy (docs/Deployment/PythonAnywhere-QA-Environment.md).

Each case starts a new interpreter, because settings are read once when Python starts.
"""
import os
import subprocess
import sys

from django.conf import settings
from django.test import SimpleTestCase

PRINT_SETTINGS = (
    "from django.conf import settings as s;"
    "print(s.DEBUG, s.ALLOWED_HOSTS, s.CSRF_TRUSTED_ORIGINS, s.SECURE_SSL_REDIRECT,"
    " s.SESSION_COOKIE_SECURE, s.CSRF_COOKIE_SECURE, s.SECRET_KEY.startswith('django-insecure-'))"
)


def read_settings(**variables):
    environment = {key: value for key, value in os.environ.items() if not key.startswith("DJANGO_")}
    environment.update(DJANGO_SETTINGS_MODULE="config.settings", **variables)
    return subprocess.run(
        [sys.executable, "-c", PRINT_SETTINGS], cwd=settings.BASE_DIR, env=environment,
        capture_output=True, text=True, timeout=60,
    )


class DeploymentSettingsTests(SimpleTestCase):
    def test_without_variables_the_local_settings_are_unchanged(self):
        result = read_settings()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "True [] [] False False False True")

    def test_online_copy_refuses_to_start_without_its_own_secret_key(self):
        for variables in ({}, {"DJANGO_SECRET_KEY": "django-insecure-copied-from-a-project"}):
            with self.subTest(variables=variables):
                result = read_settings(DJANGO_DEBUG="0", **variables)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Set DJANGO_SECRET_KEY", result.stderr)

    def test_online_copy_uses_its_own_key_hosts_and_secure_cookies(self):
        result = read_settings(
            DJANGO_DEBUG="0", DJANGO_SECRET_KEY="a-long-private-value-for-this-test-only",
            DJANGO_ALLOWED_HOSTS="qa.example.com, other.example.com",
            DJANGO_CSRF_TRUSTED_ORIGINS="https://qa.example.com",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.strip(),
            "False ['qa.example.com', 'other.example.com'] ['https://qa.example.com'] True True True False",
        )
