"""Django-side helpers for the load tests: database state and JWT tokens.

Runs with the *project* Python after `django.setup()`, against whatever
DB_NAME is exported by provision.py (always the isolated fpms_load).

Commands:
    state                  print a small JSON snapshot of the database
    tokens --out FILE --roles operator=104,supervisor=57,...
                           create lt-### users and write their JWT access
                           tokens to FILE (never printed)
"""

import argparse
import json
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "FPMS.settings")

import django  # noqa: E402

django.setup()

from administration.models import Role, User  # noqa: E402
from inventory.models import Material, StockMovement, Warehouse  # noqa: E402
from rest_framework_simplejwt.tokens import RefreshToken  # noqa: E402
from workflow.models import ProductionOrder, ProductionLine, Product  # noqa: E402

EMAIL_DOMAIN = "fpms.local"
EMAIL_PREFIX = "lt-"


def parse_roles(text):
    roles = []
    for chunk in (text or "").split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        name, _, value = chunk.partition("=")
        roles.append((name.strip(), int(value or "1")))
    return roles


def cmd_state(_args):
    print(json.dumps({
        "users": User.objects.count(),
        "lt_users": User.objects.filter(email__startswith=EMAIL_PREFIX).count(),
        "orders": ProductionOrder.objects.count(),
        "products": Product.objects.count(),
        "lines": ProductionLine.objects.count(),
        "materials": Material.objects.count(),
        "warehouses": Warehouse.objects.count(),
        "stock_movements": StockMovement.objects.count(),
    }))


def cmd_tokens(args):
    rows = []
    index = 0
    for role_name, count in parse_roles(args.roles):
        role, _ = Role.objects.get_or_create(name=role_name)
        for _ in range(count):
            index += 1
            email = f"{EMAIL_PREFIX}{index:04d}@{EMAIL_DOMAIN}"
            user = User.objects.filter(email=email).first()
            if user is None:
                user = User(
                    email=email,
                    full_name=f"حساب اختبار الحمل {index}",
                    role=role,
                    preferred_language="ar",
                    account_status=True,
                )
                user.set_unusable_password()
                user.save()
            elif user.role_id != role.id:
                user.role = role
                user.save(update_fields=["role"])
            token = str(RefreshToken.for_user(user).access_token)
            rows.append({
                "token": token,
                "role": role_name,
                "email": email,
                "user_id": user.id,
            })

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    counts = {}
    for row in rows:
        counts[row["role"]] = counts.get(row["role"], 0) + 1
    print(f"tokens={len(rows)} file={out}")
    for role, number in sorted(counts.items()):
        print(f"  {role}: {number}")


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    state = sub.add_parser("state")
    state.set_defaults(func=cmd_state)
    tokens = sub.add_parser("tokens")
    tokens.add_argument("--out", required=True)
    tokens.add_argument("--roles", required=True)
    tokens.set_defaults(func=cmd_tokens)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
