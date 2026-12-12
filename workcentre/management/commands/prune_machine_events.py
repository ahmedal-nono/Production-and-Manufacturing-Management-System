"""Delete old processed machine events.

Usage:
    python manage.py prune_machine_events --days 90
"""

from django.core.management.base import BaseCommand

from workcentre.services import prune_machine_events


class Command(BaseCommand):
    help = 'Delete processed machine events older than N days.'

    def add_arguments(self, parser):
        parser.add_argument('--days', type=int, default=90)

    def handle(self, *args, **options):
        deleted = prune_machine_events(options['days'])
        self.stdout.write(f'deleted {deleted} rows')
