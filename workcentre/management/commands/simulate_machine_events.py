"""Simulate machine events through the service layer (development/demo).

Usage:
    python manage.py simulate_machine_events --machine FM-HAMMER-01 --events 20
    python manage.py simulate_machine_events --machine WT-FILL-01 --stage 12

Refuses to run outside a database whose name ends with ``_load`` so it can
never pollute the development data.
"""

import time

from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from workflow.models import ProductionOrderStage
from workcentre.models import Machine
from workcentre.services import ingest_event


class Command(BaseCommand):
    help = 'Send synthetic count/scrap/heartbeat events to a machine.'

    def add_arguments(self, parser):
        parser.add_argument('--machine', required=True)
        parser.add_argument('--stage', type=int, default=None)
        parser.add_argument('--events', type=int, default=20)
        parser.add_argument('--interval', type=float, default=0.5)

    def handle(self, *args, **options):
        database = connection.settings_dict.get('NAME', '')
        if not str(database).endswith('_load'):
            raise CommandError(
                f'refusing to write machine events into {database!r}: '
                'the database must end with _load')

        try:
            machine = Machine.objects.get(code=options['machine'])
        except Machine.DoesNotExist:
            raise CommandError(f"unknown machine: {options['machine']}")

        stage = None
        if options['stage']:
            stage = ProductionOrderStage.objects.filter(
                pk=options['stage']).first()
            if stage is None:
                raise CommandError(f"unknown stage: {options['stage']}")
        else:
            stage = ProductionOrderStage.objects.filter(
                status='In Progress', stage__machine=machine).first()
            if stage is None:
                raise CommandError(
                    'no active stage for this machine; start one or pass '
                    '--stage')

        stamp = int(time.time())
        for index in range(options['events']):
            if index % 5 == 0:
                kind, quantity = 'heartbeat', None
            elif index % 7 == 0:
                kind, quantity = 'scrap', 1
            else:
                kind, quantity = 'count', 1
            event, created = ingest_event(machine, {
                'event_id': f'sim-{stamp}-{index}',
                'event_type': kind,
                'stage_execution': stage.pk,
                'quantity': quantity,
                'occurred_at': timezone.now(),
                'payload': {'reason': 'other'},
            })
            self.stdout.write(
                f'{index + 1:3}/{options["events"]}: {kind:<9} '
                f'-> {event.status} {event.reject_reason}')
            time.sleep(max(0.0, options['interval']))
