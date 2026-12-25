"""Settings for the online QA copy (docs/Deployment/PythonAnywhere-QA-Environment.md).

Each case starts a new interpreter, because settings are read once when Python starts.
"""
import os
import subprocess
import sys
from unittest.mock import patch

from django.conf import settings
from django.test import SimpleTestCase

PRINT_SETTINGS = (
    "from django.conf import settings as s;"
    "print(s.DEBUG, s.ALLOWED_HOSTS, s.CSRF_TRUSTED_ORIGINS, s.SECURE_SSL_REDIRECT,"
    " s.SESSION_COOKIE_SECURE, s.CSRF_COOKIE_SECURE, s.SECURE_PROXY_SSL_HEADER,"
    " s.SECRET_KEY.startswith('django-insecure-'))"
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
        self.assertEqual(result.stdout.strip(), "True [] [] False False False None True")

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
            "False ['qa.example.com', 'other.example.com'] ['https://qa.example.com'] False True True None False",
        )

    def test_the_https_redirect_is_off_until_it_is_asked_for(self):
        # Trusting a header that the host does not send would make the redirect loop.
        result = read_settings(DJANGO_DEBUG="0", DJANGO_SECRET_KEY="a-long-private-value-for-this-test-only")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(" False True True None ", result.stdout)

    def test_the_https_redirect_and_the_proxy_header_come_together(self):
        result = read_settings(
            DJANGO_DEBUG="0", DJANGO_SECRET_KEY="a-long-private-value-for-this-test-only",
            DJANGO_SSL_REDIRECT="1",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(" True True True ('HTTP_X_FORWARDED_PROTO', 'https') ", result.stdout)

    def test_password_reset_by_email_needs_a_mail_server_online(self):
        show = "from django.conf import settings as s; print(s.PASSWORD_RESET_BY_EMAIL, s.EMAIL_BACKEND, s.EMAIL_HOST)"
        online = {"DJANGO_DEBUG": "0", "DJANGO_SECRET_KEY": "a-long-private-value-for-this-test-only"}
        for variables, expected in (
            ({}, "True portal.console_email.EmailBackend localhost"),
            (online, "False django.core.mail.backends.dummy.EmailBackend localhost"),
            ({**online, "DJANGO_EMAIL_HOST": "smtp.example.com"},
             "True django.core.mail.backends.smtp.EmailBackend smtp.example.com"),
        ):
            with self.subTest(variables=variables), patch(f"{__name__}.PRINT_SETTINGS", show):
                result = read_settings(**variables)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), expected)
