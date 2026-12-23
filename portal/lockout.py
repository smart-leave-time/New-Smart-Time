"""Lock sign-in for 15 minutes after five wrong passwords.

Both sign-in pages (the portal and /admin/login/) use LockoutFormMixin, so they share one count.

One sign-in attempt goes through these steps:

1. A short transaction deletes every expired row, refuses the attempt if this user ID is locked,
   and otherwise records the try. Recording comes BEFORE the password is checked. SQLite lets only
   one writer in at a time, so the tries are numbered one by one. The sixth request at the same
   moment sees the lock, so at most five passwords are ever checked.
2. The password is checked with no transaction open, so a slow check never blocks other sign-ins.
3. After a successful sign-in a second short transaction deletes the row, which clears the count.

The row belongs to the typed user ID, real or not. The locked page is the same for both, so it
never shows whether an ID exists. A try that arrives during a lock changes nothing, so it cannot
extend the lock.
"""

import logging
from datetime import timedelta
from random import uniform
from time import sleep

from django.core.exceptions import ValidationError
from django.db import OperationalError, transaction
from django.db.models import Q
from django.utils import timezone

from .models import SignInAttempt
from .projects import write_lock

logger = logging.getLogger(__name__)

MAX_TRIES = 5
LOCK_TIME = timedelta(minutes=15)  # the lock lasts this long, and so does a quiet spell that resets the count
DATABASE_ATTEMPTS = 6  # the same limit as the other pages use when SQLite is busy

LOCKED_MESSAGE = "Too many failed sign-in attempts. Try again in 15 minutes."
BUSY_MESSAGE = "Sign-in is busy. Try again in a moment."


class SignInBusy(Exception):
    """The database stayed busy. Nothing was recorded and no password was checked."""


def now():
    return timezone.now()


def user_key(username):
    """One key for every spelling of an ID that Django would treat as the same typed ID."""
    return username.strip().casefold()[:150]


def _is_busy(error):
    return "locked" in str(error).lower()


def _wait(attempt):
    sleep(uniform(0.025, 0.075) * (attempt + 1))


def _reserve_once(key):
    """Step 1. True when this try may check the password, False when the ID is locked."""
    with transaction.atomic():
        write_lock()
        moment = now()
        # Expired: the lock has ended, or 15 minutes passed since the last try of an unlocked ID.
        SignInAttempt.objects.filter(
            Q(locked_until__lte=moment)
            | Q(locked_until__isnull=True, last_try_at__lte=moment - LOCK_TIME)
        ).delete()
        row = SignInAttempt.objects.select_for_update().filter(user_key=key).first()
        if row is None:
            SignInAttempt.objects.create(user_key=key, tries=1, last_try_at=moment)
            return True
        if row.locked_until is not None:
            return False
        row.tries += 1
        row.last_try_at = moment
        if row.tries >= MAX_TRIES:
            row.locked_until = moment + LOCK_TIME
        row.save()
        return True


def reserve_try(key):
    for attempt in range(DATABASE_ATTEMPTS):
        try:
            return _reserve_once(key)
        except OperationalError as error:
            if not _is_busy(error):
                raise
            if attempt + 1 == DATABASE_ATTEMPTS:
                raise SignInBusy from error
            _wait(attempt)


def clear_tries(key):
    """Step 3. The password was right, so start counting again from zero."""
    for attempt in range(DATABASE_ATTEMPTS):
        try:
            SignInAttempt.objects.filter(user_key=key).delete()
            return
        except OperationalError as error:
            if not _is_busy(error):
                raise
            if attempt + 1 == DATABASE_ATTEMPTS:
                # The person is signed in. A leftover count only means the next sign-in may start closer to the limit.
                logger.warning("Could not clear the sign-in count after a successful sign-in.")
                return
            _wait(attempt)


class LockoutFormMixin:
    """Put before AuthenticationForm. `refusal` holds the lock or busy text for the page."""

    refusal = None

    def clean(self):
        username = self.cleaned_data.get("username")
        password = self.cleaned_data.get("password")
        if username is None or not password:
            return super().clean()  # a blank field is a form error, not a try
        key = user_key(username)
        try:
            allowed = reserve_try(key)
        except SignInBusy:
            self.refusal = BUSY_MESSAGE
            raise ValidationError(BUSY_MESSAGE, code="busy")
        if not allowed:
            self.refusal = LOCKED_MESSAGE
            raise ValidationError(LOCKED_MESSAGE, code="locked")
        cleaned = super().clean()  # checks the password with no transaction open
        clear_tries(key)  # only reached when the sign-in is allowed
        return cleaned
