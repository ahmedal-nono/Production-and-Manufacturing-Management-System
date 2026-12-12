"""Seed representative feed-mill and water-bottling machines.

Creates demo work centres (codes starting with ``MCH-``) and machines
(``FM-`` for feed, ``WT-`` for water) at realistic automation levels. The
catalog is representative equipment for these plants, not a verified list of
any specific factory's machines.

Usage:
    python manage.py seed_machines_demo
    python manage.py seed_machines_demo --plant feed
    python manage.py seed_machines_demo --plant water --bind-stages
    python manage.py seed_machines_demo --reset
"""

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q

from workflow.models import Stage
from workcentre.models import Machine, WorkCenter

WORK_CENTERS = {
    'feed': [
        ('MCH-FEED-PREP', 'Feed mill - preparation',
         'Feed mill - preparation', 'Preparation area'),
        ('MCH-FEED-PELLET', 'Feed mill - pelleting',
         'Feed mill - pelleting', 'Pelleting area'),
        ('MCH-FEED-PACK', 'Feed mill - packing',
         'Feed mill - packing', 'Packing area'),
        ('MCH-FEED-UTIL', 'Feed mill - utilities',
         'Feed mill - utilities', 'Utility room'),
    ],
    'water': [
        ('MCH-WATER-TREAT', 'Water plant - treatment',
         'Water plant - treatment', 'Treatment area'),
        ('MCH-WATER-FILL', 'Water plant - filling',
         'Water plant - filling', 'Filling hall'),
        ('MCH-WATER-PACK', 'Water plant - packing',
         'Water plant - packing', 'Packing area'),
        ('MCH-WATER-UTIL', 'Water plant - utilities',
         'Water plant - utilities', 'Utility room'),
    ],
}

# plant, code, name, name_ar, category, level, protocol, work centre
CATALOG = [
    ('feed', 'FM-HAMMER-01', 'Hammer mill', 'المطحنة',
     'mill', 'L2', 'opcua', 'MCH-FEED-PREP'),
    ('feed', 'FM-BATCH-01', 'Batching scale', 'ميزان الجرعات',
     'mixer', 'L3', 'opcua', 'MCH-FEED-PREP'),
    ('feed', 'FM-MIXER-01', 'Mixer', 'الخلاط',
     'mixer', 'L2', 'modbus', 'MCH-FEED-PREP'),
    ('feed', 'FM-PELLET-01', 'Pellet mill', 'مكبس الحبيبات',
     'pellet', 'L2', 'opcua', 'MCH-FEED-PELLET'),
    ('feed', 'FM-COOLER-01', 'Pellet cooler', 'المبرد',
     'cooler', 'L2', 'modbus', 'MCH-FEED-PELLET'),
    ('feed', 'FM-BAG-01', 'Bagging scale', 'ميزان التعبئة',
     'bagging', 'L2', 'modbus', 'MCH-FEED-PACK'),
    ('feed', 'FM-SEW-01', 'Bag sewing machine', 'ماكينة الخياطة',
     'sewing', 'L1', 'terminal', 'MCH-FEED-PACK'),
    ('feed', 'FM-BOILER-01', 'Steam boiler', 'المرجل',
     'boiler', 'L2', 'modbus', 'MCH-FEED-UTIL'),
    ('water', 'WT-RAW-01', 'Raw water pump', 'مضخة المياه الخام',
     'pump', 'L2', 'modbus', 'MCH-WATER-TREAT'),
    ('water', 'WT-FILTER-01', 'Sand / carbon filters', 'الفلاتر الرملية والكربونية',
     'filter', 'L2', 'modbus', 'MCH-WATER-TREAT'),
    ('water', 'WT-RO-01', 'Reverse osmosis unit', 'وحدة التناضح العكسي',
     'ro', 'L3', 'opcua', 'MCH-WATER-TREAT'),
    ('water', 'WT-UV-01', 'UV sterilizer', 'جهاز الأشعة فوق البنفسجية',
     'uv', 'L2', 'modbus', 'MCH-WATER-TREAT'),
    ('water', 'WT-OZONE-01', 'Ozone generator', 'مولد الأوزون',
     'ozone', 'L2', 'modbus', 'MCH-WATER-TREAT'),
    ('water', 'WT-BLOW-01', 'Blow molding machine', 'ماكينة نفخ القوارير',
     'blower', 'L3', 'opcua', 'MCH-WATER-FILL'),
    ('water', 'WT-FILL-01', 'Filling machine', 'ماكينة التعبئة',
     'filler', 'L3', 'opcua', 'MCH-WATER-FILL'),
    ('water', 'WT-CAP-01', 'Capping machine', 'ماكينة السدادات',
     'capper', 'L2', 'modbus', 'MCH-WATER-FILL'),
    ('water', 'WT-LABEL-01', 'Labeling machine', 'ماكينة الملصقات',
     'labeler', 'L2', 'modbus', 'MCH-WATER-PACK'),
    ('water', 'WT-PALLET-01', 'Shrink wrap and palletizer', 'التغليف والطبليات',
     'palletizer', 'L3', 'opcua', 'MCH-WATER-PACK'),
    ('water', 'WT-COMP-01', 'Air compressor', 'ضاغط الهواء',
     'compressor', 'L2', 'modbus', 'MCH-WATER-UTIL'),
]

# category -> words found in routing stage names
STAGE_KEYWORDS = {
    'mill': ('grind', 'mill', 'طحن'),
    'mixer': ('mix', 'batch', 'خلط'),
    'pellet': ('pellet', 'حبيب'),
    'cooler': ('cool', 'تبريد'),
    'bagging': ('bag', 'pack', 'تعبئة'),
    'boiler': ('boiler', 'steam', 'مرجل'),
    'pump': ('pump', 'ضخ'),
    'filter': ('filter', 'ترشيح'),
    'ro': ('osmosis', 'ro', 'تناضح'),
    'uv': ('uv', 'أشعة'),
    'ozone': ('ozone', 'أوزون'),
    'blower': ('blow', 'نفخ'),
    'filler': ('fill', 'تعبئة'),
    'capper': ('cap', 'سدادة'),
    'labeler': ('label', 'ملصق'),
    'palletizer': ('pallet', 'shrink', 'تغليف'),
}

FEED_PREFIXES = ('FM-',)
WATER_PREFIXES = ('WT-',)


class Command(BaseCommand):
    help = ('Create representative machines for the feed-mill and water '
            'plants (idempotent by machine code).')

    def add_arguments(self, parser):
        parser.add_argument('--plant', choices=['feed', 'water', 'both'],
                            default='both')
        parser.add_argument('--reset', action='store_true',
                            help='Delete demo machines/work centres first.')
        parser.add_argument('--bind-stages', action='store_true',
                            help='Bind machines to matching routing stages.')

    def handle(self, *args, **options):
        plants = (['feed', 'water'] if options['plant'] == 'both'
                  else [options['plant']])
        created_machines = []
        with transaction.atomic():
            if options['reset']:
                self._reset()
            centers = self._centers(plants)
            created_machines = self._machines(plants, centers)
            if options['bind_stages']:
                self._bind_stages(created_machines)
        self.stdout.write(self.style.SUCCESS(
            f'Machines ready: {len(created_machines)} for '
            f'{", ".join(plants)}.'))

    def _reset(self):
        prefixes = FEED_PREFIXES + WATER_PREFIXES
        query = Q()
        for prefix in prefixes:
            query |= Q(code__startswith=prefix)
        deleted, _ = Machine.objects.filter(query).delete()
        WorkCenter.objects.filter(code__startswith='MCH-').delete()
        self.stdout.write(f'  reset: removed {deleted} demo rows')

    def _centers(self, plants):
        centers = {}
        for plant in plants:
            for code, name, name_ar, location in WORK_CENTERS[plant]:
                center, _ = WorkCenter.objects.get_or_create(
                    code=code,
                    defaults={
                        'name': name, 'name_ar': name_ar,
                        'location': location,
                        'status': 'Active',
                    },
                )
                centers[code] = center
        return centers

    def _machines(self, plants, centers):
        machines = []
        for (plant, code, name, name_ar, category, level, protocol,
             center_code) in CATALOG:
            if plant not in plants:
                continue
            machine, created = Machine.objects.get_or_create(
                code=code,
                defaults={
                    'name': name,
                    'name_ar': name_ar,
                    'work_center': centers[center_code],
                    'category': category,
                    'automation_level': level,
                    'protocol': protocol,
                    'heartbeat_timeout_s': 300,
                    'quality_gate_required': category in ('filler', 'pellet'),
                    'countersign_quality': True,
                    'supervisor_approval_required': level in ('L3', 'L4'),
                    'is_active': True,
                },
            )
            machines.append(machine)
            self.stdout.write(
                f'  {"+" if created else "="} {machine.code} '
                f'{machine.name} ({machine.automation_level})')
        return machines

    def _bind_stages(self, machines):
        bound = 0
        for machine in machines:
            words = STAGE_KEYWORDS.get(machine.category, ())
            if not words:
                continue
            query = Q()
            for word in words:
                query |= Q(name__icontains=word)
            stage = Stage.objects.filter(query, machine__isnull=True).first()
            if stage is None:
                continue
            stage.machine = machine
            stage.save(update_fields=['machine'])
            bound += 1
            self.stdout.write(
                f'  bound {machine.code} -> stage {stage.name}')
        if not bound:
            self.stdout.write('  no matching stages to bind')
