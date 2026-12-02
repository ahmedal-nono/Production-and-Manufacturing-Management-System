"""Create the baseline warehouse, and optionally a small demo dataset.

Usage:
    python manage.py seed_base          # MAIN warehouse only
    python manage.py seed_base --demo   # + materials, BOM, production line,
                                        #   demo order and opening stock

The command is idempotent: running it twice never duplicates rows or stock.
"""

from datetime import timedelta
from decimal import Decimal
import re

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
CORRUPTED_ARABIC = re.compile(r'\?{2,}')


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

    def _repair_arabic(self, obj, values):
        """Repair empty or corrupted Arabic labels on an existing row.

        Older databases may hold ``?????`` in ``*_ar`` columns when the demo
        data was inserted with a non-UTF-8 console. Re-running the seed
        restores the source values without touching clean translations.
        """
        updates = {}
        for field, value in values.items():
            if not field.endswith('_ar') or not value:
                continue
            current = getattr(obj, field, '') or ''
            if not current.strip() or CORRUPTED_ARABIC.search(current):
                updates[field] = value
        if updates:
            for field, value in updates.items():
                setattr(obj, field, value)
            obj.save(update_fields=list(updates))
            self.created.append(
                f'repaired {obj._meta.model_name} {obj.pk} '
                f'({", ".join(updates)})')
        return obj

    def _warehouse(self):
        values = {
            'name': 'Main store',
            'name_ar': 'المخزن الرئيسي',
            'location': 'Main plant',
            'location_ar': 'المصنع الرئيسي',
        }
        warehouse, created = Warehouse.objects.get_or_create(
            code='MAIN', defaults=values)
        self._track(created, 'warehouse MAIN')
        return self._repair_arabic(warehouse, values)

    def _material(self, code, defaults):
        material, created = Material.objects.get_or_create(
            code=code, defaults=defaults)
        self._track(created, f'material {code}')
        return self._repair_arabic(material, defaults)

    def _opening_stock(self, warehouse, material, quantity):
        notes = 'Opening balance created by seed_base --demo.'
        notes_ar = 'رصيد افتتاحي أُنشئ بواسطة seed_base --demo.'
        existing = StockMovement.objects.filter(
            material=material, warehouse=warehouse,
            reference=OPENING_REFERENCE).first()
        if existing is not None:
            current = existing.notes_ar or ''
            if not current.strip() or CORRUPTED_ARABIC.search(current):
                StockMovement.objects.filter(pk=existing.pk).update(
                    notes_ar=notes_ar)
                self.created.append(
                    f'repaired stockmovement {existing.pk} (notes_ar)')
            self.existing.append(f'opening stock {material.code}')
            return
        StockMovement.objects.create(
            material=material,
            warehouse=warehouse,
            movement_type='receipt',
            quantity=quantity,
            unit_cost=material.unit_cost,
            reference=OPENING_REFERENCE,
            notes=notes,
            notes_ar=notes_ar,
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
            'notes_ar': 'لوح فولاذي مدرفل على البارد يُستخدم في الهياكل.',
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
            'notes_ar': 'برغي M8 مطلي بالزنك.',
        })

        self._opening_stock(warehouse, steel, Decimal('200'))
        self._opening_stock(warehouse, bolt, Decimal('50'))

        bom_values = {
            'product_code': 'FG-FRAME',
            'status': 'Approved',
            'name_ar': 'تركيبة هيكل فولاذي',
        }
        bom = (
            BOM.objects.filter(product_code='FG-FRAME').first()
            or BOM.objects.filter(name='Steel frame BOM').first()
        )
        if bom is None:
            bom = BOM.objects.create(
                name='Steel frame BOM', version='1.0', **bom_values)
            created = True
        else:
            created = False
        self._track(created, 'BOM Steel frame BOM')
        bom_updates = {}
        if bom.product_code != 'FG-FRAME':
            bom_updates['product_code'] = 'FG-FRAME'
        if bom_updates:
            for field, value in bom_updates.items():
                setattr(bom, field, value)
            bom.save(update_fields=list(bom_updates))
        self._repair_arabic(bom, bom_values)

        product_values = {
            'sku': 'FG-FRAME',
            'name_ar': 'هيكل فولاذي',
            'category': 'Furniture',
            'specifications': 'Welded steel frame, 1200x800 mm',
            'specifications_ar': 'هيكل فولاذي ملحوم، 1200x800 مم',
            'bom': bom,
        }
        product = (
            Product.objects.filter(sku='FG-FRAME').first()
            or Product.objects.filter(name='Steel frame').first()
        )
        if product is None:
            product = Product.objects.create(
                name='Steel frame', **product_values)
            created = True
        else:
            created = False
        self._track(created, 'product FG-FRAME')
        self._repair_arabic(product, product_values)
        changed = []
        if product.bom_id != bom.id:
            product.bom = bom
            changed.append('bom')
        if not product.sku:
            product.sku = 'FG-FRAME'
            changed.append('sku')
        if changed:
            product.save(update_fields=changed)

        workflow_values = {
            'description': 'Cut, weld and finish the steel frame.',
            'description_ar': 'قص ولحام وتشطيب الهيكل الفولاذي.',
            'name_ar': 'مسار هيكل فولاذي',
        }
        workflow, created = Workflow.objects.get_or_create(
            name='Steel frame routing', product=product,
            defaults=workflow_values)
        self._track(created, 'workflow Steel frame routing')
        self._repair_arabic(workflow, workflow_values)
        if product.workflow_id != workflow.id:
            product.workflow = workflow
            product.save(update_fields=['workflow'])

        stage_values = {
            'description': 'Cut the steel sheet to length.',
            'description_ar': 'قص لوح الفولاذ إلى الطول المطلوب.',
            'name_ar': 'القص',
            'duration': 60,
        }
        stage, created = Stage.objects.get_or_create(
            workflow=workflow, name='Cutting', defaults=stage_values)
        self._track(created, 'stage Cutting')
        self._repair_arabic(stage, stage_values)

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
            self._repair_arabic(component, defaults)

        line_values = {
            'line_name_ar': 'خط التجميع 1',
            'capacity_limit': 500,
            'oee_target': 85,
            'units_per_hour': 60,
            'status': 'Active',
            'maintenance_schedule': 'Monthly',
            'maintenance_schedule_ar': 'شهري',
            'preferred_shift': 'Morning',
            'preferred_shift_ar': 'الصباحية',
        }
        line, created = ProductionLine.objects.get_or_create(
            line_name='Assembly line 1', defaults=line_values)
        self._track(created, 'production line Assembly line 1')
        self._repair_arabic(line, line_values)

        start = timezone.now()
        order_values = {
            'order_name': 'Demo steel frame order',
            'order_name_ar': 'أمر إنتاج تجريبي لهيكل فولاذي',
            'priority': 'Medium',
            'product': product,
            'quantity': 10,
            'start_date': start,
            'end_date': start + timedelta(days=7),
            'production_line': line,
            'status': 'Pending',
        }
        order, created = ProductionOrder.objects.get_or_create(
            order_number='PO-DEMO-0001', defaults=order_values)
        self._track(created, 'production order PO-DEMO-0001')
        self._repair_arabic(order, order_values)
        order.sync_stage_executions()
