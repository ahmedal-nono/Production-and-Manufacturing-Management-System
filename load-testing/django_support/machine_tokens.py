"""Write per-machine API tokens for the load-test scenarios.

Runs with the *project* Python against the isolated load database. Tokens are
written to a JSON file (never printed): each row has the machine code, its API
token and an in-progress stage when one exists.

Usage:
    python django_support/machine_tokens.py --out machine_tokens.local.json --count 12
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
from rest_framework.authtoken.models import Token  # noqa: E402
from workcentre.models import Machine  # noqa: E402
from workflow.models import ProductionOrderStage  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--count", type=int, default=12)
    args = parser.parse_args()

    role, _ = Role.objects.get_or_create(name="machine")
    machines = Machine.objects.filter(is_active=True).order_by("code")[:args.count]
    rows = []
    with_stage = 0
    for machine in machines:
        email = f"machine-{machine.code.lower()}@fpms.local"
        user = User.objects.filter(email=email).first()
        if user is None:
            user = User(email=email, full_name=f"Machine {machine.code}",
                        role=role, account_status=True)
            user.set_unusable_password()
            user.save()
        elif user.role_id != role.id:
            user.role = role
            user.save(update_fields=["role"])
        if machine.service_user_id != user.id:
            machine.service_user = user
            machine.save(update_fields=["service_user"])
        token, _ = Token.objects.get_or_create(user=user)

        stage = ProductionOrderStage.objects.filter(
            status="In Progress", stage__machine=machine).values_list(
            "id", flat=True).first()
        if stage is None:
            stage = ProductionOrderStage.objects.filter(
                status="In Progress", stage__machine__isnull=True
            ).values_list("id", flat=True).first()
        if stage:
            with_stage += 1
        rows.append({
            "machine": machine.code,
            "token": token.key,
            "stage_execution": stage,
        })

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    print(f"machine tokens: {len(rows)} written to {out.name} "
          f"(with an in-progress stage: {with_stage})")


if __name__ == "__main__":
    main()
