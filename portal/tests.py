from django.test import TestCase

# Create your tests here.
from django.test import TestCase
from django.contrib.auth import get_user_model


class EnvironmentTest(TestCase):

    def test_user_creation(self):
        User = get_user_model()

        user = User.objects.create_user(
            username="test_employee"
        )

        self.assertEqual(
            user.username,
            "test_employee"
        )