"""Test-only import fixtures; never called by application code.

Older read-only tests manufacture statuses without submission events. PB05 now
forbids those transitions in normal writes. Keep those tests' assertions intact
by creating their deliberately historical/imported states under a scoped bypass.
"""
from django.db import connection, transaction


def set_fixture_status(rows, status, **fields):
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SELECT sql FROM sqlite_master WHERE type='trigger' AND name='pb05_legacy_state'")
        guard = cursor.fetchone()
        if guard:
            cursor.execute("DROP TRIGGER pb05_legacy_state")
        try:
            rows.update(status=status, **fields)
        finally:
            if guard:
                cursor.execute(guard[0])
