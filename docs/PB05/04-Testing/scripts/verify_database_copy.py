"""Verify upgrades on a NEW copy. Never migrate the supplied source database.

Usage: python verify_database_copy.py --source <existing.sqlite3> --copy <new.sqlite3>
Run with the project's Python environment. The destination must not exist.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys


def snapshot(db, portal_only=True):
    with sqlite3.connect(db.as_uri() + "?mode=ro", uri=True) as con:
        condition = "name LIKE 'portal_%'" if portal_only else "name NOT LIKE 'sqlite_%'"
        tables = [r[0] for r in con.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND {condition} ORDER BY name")]
        rows = {table: con.execute(f'SELECT * FROM "{table}" ORDER BY 1').fetchall() for table in tables}
        triggers = dict(con.execute("SELECT name,sql FROM sqlite_master WHERE type='trigger'"))
    return rows, triggers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--copy", required=True, type=Path)
    args = parser.parse_args()
    source, copy = args.source.resolve(strict=True), args.copy.resolve()
    if source == copy or copy.exists():
        parser.error("Choose a new destination file distinct from the source.")
    copy.parent.mkdir(parents=True, exist_ok=True)
    original_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    original_rows, _ = snapshot(source)
    all_original_rows, _ = snapshot(source, portal_only=False)
    with sqlite3.connect(source.as_uri() + "?mode=ro", uri=True) as src:
        with sqlite3.connect(copy) as dest:
            src.backup(dest)
    root = Path(__file__).resolve().parents[4]
    script = """
import os
os.environ['DJANGO_SETTINGS_MODULE']='config.settings'
from django.conf import settings
settings.DATABASES['default']['NAME']=os.environ['PB05_COPY_DATABASE']
import django
django.setup()
from django.core.management import call_command
call_command('migrate', 'portal', os.environ['PB05_COPY_TARGET'], verbosity=0)
call_command('check_records')
"""
    def migrate(target):
        result = subprocess.run([sys.executable, "-c", script], cwd=root, capture_output=True, text=True,
            env={**os.environ, "PB05_COPY_DATABASE": str(copy), "PB05_COPY_TARGET": target}, timeout=120)
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)
        return result.stdout.strip()
    migrate("0016_pb12_linked_ids")
    baseline, old_triggers = snapshot(copy)
    summary = migrate("0018_pb05_complete_resubmission")
    upgraded, new_triggers = snapshot(copy)
    all_upgraded_rows, _ = snapshot(copy, portal_only=False)
    assert all(upgraded[t] == records for t, records in original_rows.items()), "An original row changed"
    assert all(upgraded[t] == records for t, records in baseline.items()), "A Sprint 1 baseline row changed"
    # Auth, sessions and existing Django metadata must also survive. New permission,
    # content-type and migration rows are allowed; no existing row may be changed.
    assert all(set(records) <= set(all_upgraded_rows[t]) for t, records in all_original_rows.items()), "An existing row outside the portal tables changed"
    protected = {name: sql for name, sql in old_triggers.items() if name.startswith(("pb11_", "pb12_"))}
    assert protected.items() <= new_triggers.items(), "A PB11/PB12 guard changed"
    migrate("0016_pb12_linked_ids")
    assert snapshot(copy) == (baseline, old_triggers), "Safe reversal did not restore the baseline"
    migrate("0018_pb05_complete_resubmission")
    with sqlite3.connect(copy.as_uri() + "?mode=ro", uri=True) as con:
        integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
        foreign_keys = con.execute("PRAGMA foreign_key_check").fetchall()
    assert integrity == "ok" and not foreign_keys
    assert hashlib.sha256(source.read_bytes()).hexdigest() == original_hash, "Source file changed"
    print(json.dumps({"source_unchanged": True, "source_sha256": original_hash,
        "migration_target": "0018_pb05_complete_resubmission",
        "original_rows_preserved": sum(map(len, original_rows.values())),
        "all_existing_rows_preserved": sum(map(len, all_original_rows.values())),
        "existing_tables_checked": len(all_original_rows),
        "baseline_rows_preserved": sum(map(len, baseline.values())),
        "baseline_triggers": len(old_triggers), "pb05_triggers": len(new_triggers),
        "pb11_pb12_triggers_unchanged": len(protected), "safe_reversal": "passed",
        "integrity_check": integrity, "foreign_key_violations": len(foreign_keys),
        "check_records": summary}, indent=2))


if __name__ == "__main__":
    main()
