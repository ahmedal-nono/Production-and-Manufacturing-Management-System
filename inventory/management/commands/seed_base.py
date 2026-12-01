"""Create the baseline warehouse, and optionally a small demo dataset.

Usage:
    python manage.py seed_base          # MAIN warehouse only
    python manage.py seed_base --demo   # + materials, BOM, production line,
                                        #   demo order and opening stock

The command is idempotent: running it twice never duplicates rows or stock.
"""

from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from inventory.models import Material, StockMovement, Warehouse
from workflow.models import (
    BOM,
    Component,
    ProductionLine,
    ProductionOrder,
    Product,
    Stage,
    Workflow,
)

OPENING_REFERENCE = 'SEED-OPENING'


class Command(BaseCommand):
    help = (
        'Create the MAIN warehouse (idempotent). With --demo also add '
        'materials, a BOM, a production line and a demo production order.')

    def add_arguments(self, parser):
        parser.add_argument(
            '--demo', action='store_true',
            help='Also create the demo materials, BOM and production order.')

    def handle(self, *args, **options):
        self.created = []
        self.existing = []

        with transaction.atomic():
            warehouse = self._warehouse()
            if options['demo']:
                self._demo(warehouse)

        for label in self.created:
            self.stdout.write(self.style.SUCCESS(f'  + {label}'))
        for label in self.existing:
            self.stdout.write(f'  = {label}')
        self.stdout.write(self.style.SUCCESS('Base data is ready.'))

    # -- helpers ---------------------------------------------------------
    def _track(self, created, label):
        (self.created if created else self.existing).append(label)
        return created

    def _warehouse(self):
        warehouse, created = Warehouse.objects.get_or_create(
            code='MAIN',
            defaults={
                'name': 'Main store',
                'name_ar': 'المخزن الرئيسي',
                'location': 'Main plant',
                'location_ar': 'المصنع الرئيسي',
            },
        )
        self._track(created, 'warehouse MAIN')
        return warehouse

    def _material(self, code, defaults):
        material, created = Material.objects.get_or_create(
            code=code, defaults=defaults)
        self._track(created, f'material {code}')
        return material

    def _opening_stock(self, warehouse, material, quantity):
        if StockMovement.objects.filter(
                material=material, warehouse=warehouse,
                reference=OPENING_REFERENCE).exists():
            self.existing.append(f'opening stock {material.code}')
            return
        StockMovement.objects.create(
            material=material,
            warehouse=warehouse,
            movement_type='receipt',
            quantity=quantity,
            unit_cost=material.unit_cost,
            reference=OPENING_REFERENCE,
            notes='Opening balance created by seed_base --demo.',
        )
        self.created.append(f'opening stock {material.code}')

    def _demo(self, warehouse):
        steel = self._material('MAT-STEEL', {
            'name': 'Steel sheet',
            'name_ar': 'لوح فولاذي',
            'category': 'raw',
            'unit': 'kg',
            'unit_cost': Decimal('2.50'),
            'reorder_point': Decimal('50'),
            'safety_stock': Decimal('20'),
            'notes': 'Cold-rolled steel sheet used for frames.',
        })
        bolt = self._material('MAT-BOLT', {
            'name': 'Hex bolt M8',
            'name_ar': 'برغي سداسي M8',
            'category': 'component',
            'unit': 'pcs',
            'unit_cost': Decimal('0.40'),
            'reorder_point': Decimal('100'),
            'safety_stock': Decimal('25'),
            'notes': 'Zinc-plated M8 bolt.',
        })

        self._opening_stock(warehouse, steel, Decimal('200'))
        self._opening_stock(warehouse, bolt, Decimal('50'))

        bom, created = BOM.objects.get_or_create(
            name='Steel frame BOM', version='1.0',
            defaults={'product_code': 'FG-FRAME', 'status': 'Approved'},
        )
        self._track(created, 'BOM Steel frame BOM')

        product, created = Product.objects.get_or_create(
            name='Steel frame',
            defaults={
                'sku': 'FG-FRAME',
                'name_ar': 'هيكل فولاذي',
                'category': 'Furniture',
                'specifications': 'Welded steel frame, 1200x800 mm',
                'specifications_ar': 'هيكل فولاذي ملحوم، 1200x800 مم',
                'bom': bom,
            },
        )
        self._track(created, 'product FG-FRAME')
        if product.bom_id != bom.id:
            product.bom = bom
            product.save(update_fields=['bom'])

        workflow, created = Workflow.objects.get_or_create(
            name='Steel frame routing', product=product,
            defaults={
                'description': 'Cut, weld and finish the steel frame.',
                'name_ar': 'مسار هيكل فولاذي',
            },
        )
        self._track(created, 'workflow Steel frame routing')
        if product.workflow_id != workflow.id:
            product.workflow = workflow
            product.save(update_fields=['workflow'])

        stage, created = Stage.objects.get_or_create(
            workflow=workflow, name='Cutting',
            defaults={
                'description': 'Cut the steel sheet to length.',
                'name_ar': 'القص',
                'duration': 60,
            },
        )
        self._track(created, 'stage Cutting')

        for part_number, defaults in (
            ('MAT-STEEL', {
                'name': 'Steel sheet',
                'name_ar': 'لوح فولاذي',
                'quantity': 2,
                'unit': 'kg',
                'unit_cost': Decimal('2.50'),
                'material': steel,
            }),
            ('MAT-BOLT', {
                'name': 'Hex bolt M8',
                'name_ar': 'برغي سداسي M8',
                'quantity': 4,
                'unit': 'pcs',
                'unit_cost': Decimal('0.40'),
                'material': bolt,
            }),
        ):
            component, created = Component.objects.get_or_create(
                bom=bom, part_number=part_number, defaults=defaults)
            self._track(created, f'component {part_number}')

        line, created = ProductionLine.objects.get_or_create(
            line_name='Assembly line 1',
            defaults={
                'line_name_ar': 'خط التجميع 1',
                'capacity_limit': 500,
                'oee_target': 85,
                'units_per_hour': 60,
                'status': 'Active',
                'maintenance_schedule': 'Monthly',
                'maintenance_schedule_ar': 'شهري',
                'preferred_shift': 'Morning',
                'preferred_shift_ar': 'الصباحية',
            },
        )
        self._track(created, 'production line Assembly line 1')

        start = timezone.now()
        order, created = ProductionOrder.objects.get_or_create(
            order_number='PO-DEMO-0001',
            defaults={
                'order_name': 'Demo steel frame order',
                'order_name_ar': 'أمر إنتاج تجريبي لهيكل فولاذي',
                'priority': 'Medium',
                'product': product,
                'quantity': 10,
                'start_date': start,
                'end_date': start + timedelta(days=7),
                'production_line': line,
                'status': 'Pending',
            },
        )
        self._track(created, 'production order PO-DEMO-0001')
        order.sync_stage_executions()
