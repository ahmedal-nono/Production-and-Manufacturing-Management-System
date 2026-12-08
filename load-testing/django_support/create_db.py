"""Create (or drop) the isolated load-test database.

Runs with the *project* Python (it needs mysqlclient), not the load-testing
venv. Connection details come from the project .env, overridable through
FPMS_DB_* environment variables.

Usage:
    python django_support/create_db.py --database fpms_load
    python django_support/create_db.py --database fpms_load --drop
"""

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402

import MySQLdb  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", required=True)
    parser.add_argument("--drop", action="store_true")
    args = parser.parse_args()

    name = args.database
    if not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise SystemExit(f"unsafe database name: {name!r}")

    settings = common.db_settings()
    conn = MySQLdb.connect(
        host=settings["host"], port=settings["port"],
        user=settings["user"], passwd=settings["password"],
        charset="utf8mb4",
    )
    try:
        cursor = conn.cursor()
        if args.drop:
            cursor.execute(f"DROP DATABASE IF EXISTS `{name}`")
            print(f"dropped database {name}")
        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{name}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.execute(f"SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA "
                       f"WHERE SCHEMA_NAME = %s", [name])
        if not cursor.fetchone():
            raise SystemExit(f"database {name} was not created")
        conn.commit()
        print(f"database {name} is ready on "
              f"{settings['host']}:{settings['port']}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
