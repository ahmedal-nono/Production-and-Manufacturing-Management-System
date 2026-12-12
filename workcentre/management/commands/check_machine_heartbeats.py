"""Open downtime for machines whose heartbeat stopped.

Usage:
    python manage.py check_machine_heartbeats
    python manage.py check_machine_heartbeats --dry-run

Can run from cron / Task Scheduler, or through the registered background job
``machines.heartbeat_watchdog``.
"""

import json

from django.core.management.base import BaseCommand

from workcentre.services import check_silent_machines


class Command(BaseCommand):
    help = 'Open a downtime for every machine that stopped sending heartbeats.'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        result = check_silent_machines(dry_run=options['dry_run'])
        self.stdout.write(json.dumps(result, ensure_ascii=False, indent=2))
