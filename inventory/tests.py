from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from administration.models import Role, User
from workflow.models import (
    BOM,
    Component,
    ProductionLine,
    ProductionOrder,
    ProductionOrderStage,
    Product,
)

from .models import Material, OrderMaterial, StockBalance, Warehouse


def make_user(role_name='production_manager'):
    role, _ = Role.objects.get_or_create(name=role_name)
    return User.objects.create_user(
        email=f'{role_name}@example.com',
        full_name='Test User',
        password='secret1234',
        role=role,
    )


def make_warehouse(code='MAIN'):
    return Warehouse.objects.create(
        name='Main store', name_ar='المخزن الرئيسي', code=code)


def make_material(code='MAT-1', reorder_point='10', unit_cost='2.50'):
    return Material.objects.create(
        name='Steel sheet', name_ar='صفيحة فولاذ', code=code,
        category='raw', unit='kg', unit_cost=Decimal(unit_cost),
        reorder_point=Decimal(reorder_point),
    )


def make_order(quantity=10):
    line = ProductionLine.objects.create(
        line_name='Line A', capacity_limit=100, oee_target=90,
        status='Active', maintenance_schedule='None', preferred_shift='Day',
    )
    product = Product.objects.create(
        name='Widget', specifications='')
    start = timezone.now()
    return ProductionOrder.objects.create(
        order_name='Order A', priority='High', product=product,
        quantity=quantity, start_date=start,
        end_date=start + timedelta(days=2), production_line=line,
    )


class StockMovementTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = make_user()
        self.client.force_authenticate(user=self.user)
        self.warehouse = make_warehouse()
        self.material = make_material()
        self.url = '/api/inventory/stock-movements/'

    def post(self, **overrides):
        payload = {
            'material': self.material.pk,
            'warehouse': self.warehouse.pk,
            'movement_type': 'receipt',
            'quantity': '100',
        }
        payload.update(overrides)
        return self.client.post(self.url, payload, format='json')

    def balance(self):
        return StockBalance.objects.get(
            material=self.material, warehouse=self.warehouse).quantity

    def test_receipt_then_issue_updates_balance(self):
        response = self.post()
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(self.balance(), Decimal('100'))

        response = self.post(movement_type='issue', quantity='30')
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(self.balance(), Decimal('70'))

    def test_issue_cannot_drive_stock_negative(self):
        self.post(quantity='10')
        response = self.post(movement_type='issue', quantity='11')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('quantity', response.json())
        self.assertEqual(self.balance(), Decimal('10'))

    def test_return_adds_stock_and_adjustment_can_be_negative(self):
        self.post(quantity='20')
        self.assertEqual(
            self.post(movement_type='return', quantity='5').status_code, 201)
        self.assertEqual(self.balance(), Decimal('25'))

        response = self.post(movement_type='adjustment', quantity='-4')
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(self.balance(), Decimal('21'))

    def test_deleting_a_movement_reverses_the_balance(self):
        created = self.post(quantity='40').json()
        self.assertEqual(self.balance(), Decimal('40'))

        response = self.client.delete(f"{self.url}{created['id']}/")
        self.assertEqual(response.status_code, 204, response.content)
        self.assertEqual(self.balance(), Decimal('0'))

    def test_movements_are_immutable(self):
        created = self.post(quantity='40').json()
        response = self.client.patch(
            f"{self.url}{created['id']}/", {'quantity': '5'}, format='json')
        self.assertEqual(response.status_code, 405, response.content)

    def test_operator_may_record_movements_but_not_edit_materials(self):
        operator = make_user('operator')
        self.client.force_authenticate(user=operator)
        self.assertEqual(self.post(quantity='3').status_code, 201)

        response = self.client.post('/api/inventory/materials/', {
            'name': 'Bolt', 'code': 'BLT-1', 'unit': 'pcs',
            'unit_cost': '1.00',
        }, format='json')
        self.assertEqual(response.status_code, 403, response.content)


class InventoryCatalogTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(user=make_user())
        self.warehouse = make_warehouse()
        self.material = make_material()

    def test_low_stock_endpoint_and_summary(self):
        StockBalance.objects.create(
            material=self.material, warehouse=self.warehouse,
            quantity=Decimal('100'))

        response = self.client.get('/api/inventory/materials/low-stock/')
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json(), [])

        StockBalance.objects.filter(
            material=self.material, warehouse=self.warehouse).update(
            quantity=Decimal('4'))
        response = self.client.get('/api/inventory/materials/low-stock/')
        self.assertEqual(len(response.json()), 1)
        self.assertTrue(response.json()[0]['is_low_stock'])

        summary = self.client.get('/api/inventory/summary/')
        self.assertEqual(summary.status_code, 200, summary.content)
        data = summary.json()
        self.assertEqual(data['materials'], 1)
        self.assertEqual(data['low_stock_count'], 1)
        self.assertEqual(data['stock_value'], '10.00')

    def test_material_on_hand_is_annotated_in_the_list(self):
        StockBalance.objects.create(
            material=self.material, warehouse=self.warehouse,
            quantity=Decimal('12.5'))
        response = self.client.get('/api/inventory/materials/')
        row = response.json()[0]
        self.assertEqual(Decimal(row['on_hand']), Decimal('12.500'))
        self.assertEqual(row['stock_value'], '31.25')

    def test_warehouse_codes_are_unique(self):
        response = self.client.post('/api/inventory/warehouses/', {
            'name': 'Second', 'code': 'MAIN',
        }, format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('code', response.json())


class OrderMaterialTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(user=make_user())
        self.warehouse = make_warehouse()
        self.material = make_material()
        self.order = make_order(quantity=10)

        bom = BOM.objects.create(
            name='Widget BOM', product_code='WGT', version='1',
            status='Approved')
        Component.objects.create(
            bom=bom, name='Steel', part_number='MAT-1', quantity=2,
            unit='kg', unit_cost=Decimal('2.50'), material=self.material)
        self.order.product.bom = bom
        self.order.product.save(update_fields=['bom'])

    def generate(self):
        return self.client.post(
            '/api/inventory/requirements/generate/',
            {'production_order': self.order.pk}, format='json')

    def test_generate_requirements_from_bom(self):
        response = self.generate()
        self.assertEqual(response.status_code, 200, response.content)
        data = response.json()
        self.assertEqual(data['created'], 1)
        requirement = OrderMaterial.objects.get(production_order=self.order)
        self.assertEqual(requirement.required_quantity, Decimal('20'))

    def test_issue_updates_requirement_and_links_stage(self):
        self.generate()
        requirement = OrderMaterial.objects.get(production_order=self.order)
        StockBalance.objects.create(
            material=self.material, warehouse=self.warehouse,
            quantity=Decimal('50'))
        stage = ProductionOrderStage.objects.create(
            production_order=self.order, stage_name='Cutting', sequence=1)

        response = self.client.post(
            f'/api/inventory/requirements/{requirement.pk}/issue/',
            {
                'warehouse': self.warehouse.pk,
                'quantity': '5',
                'stage_execution': stage.pk,
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201, response.content)
        data = response.json()
        self.assertEqual(Decimal(data['issued_quantity']), Decimal('5'))
        self.assertEqual(Decimal(data['remaining_quantity']), Decimal('15'))

        movement = self.order.material_movements.get()
        self.assertEqual(movement.movement_type, 'issue')
        self.assertEqual(movement.stage_execution_id, stage.pk)

    def test_issue_requires_stock_and_a_stage_of_the_same_order(self):
        self.generate()
        requirement = OrderMaterial.objects.get(production_order=self.order)
        StockBalance.objects.create(
            material=self.material, warehouse=self.warehouse,
            quantity=Decimal('2'))

        response = self.client.post(
            f'/api/inventory/requirements/{requirement.pk}/issue/',
            {'warehouse': self.warehouse.pk, 'quantity': '5'},
            format='json',
        )
        self.assertEqual(response.status_code, 400, response.content)

        other = make_order()
        foreign_stage = ProductionOrderStage.objects.create(
            production_order=other, stage_name='Other', sequence=1)
        response = self.client.post(
            f'/api/inventory/requirements/{requirement.pk}/issue/',
            {
                'warehouse': self.warehouse.pk,
                'quantity': '1',
                'stage_execution': foreign_stage.pk,
            },
            format='json',
        )
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('stage_execution', response.json())

    def test_shortage_filter_lists_open_requirements(self):
        self.generate()
        response = self.client.get(
            '/api/inventory/requirements/', {'shortages': '1'})
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(len(response.json()), 1)

        requirement = OrderMaterial.objects.get(production_order=self.order)
        requirement.issued_quantity = requirement.required_quantity
        requirement.save(update_fields=['issued_quantity'])
        response = self.client.get(
            '/api/inventory/requirements/', {'shortages': '1'})
        self.assertEqual(response.json(), [])


class BomMaterialLinkTests(TestCase):
    """The BOM editor must keep its inventory links across updates."""

    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(user=make_user())
        self.material = make_material()

    def test_component_material_survives_bom_update(self):
        payload = {
            'name': 'Widget BOM',
            'name_ar': '',
            'product_code': 'WGT',
            'version': '1',
            'status': 'Approved',
            'components': [
                {
                    'name': 'Steel',
                    'name_ar': '',
                    'part_number': 'C-1',
                    'quantity': 2,
                    'unit': 'kg',
                    'unit_cost': '2.50',
                    'material': self.material.pk,
                },
            ],
        }
        created = self.client.post('/api/boms/', payload, format='json')
        self.assertEqual(created.status_code, 201, created.content)
        bom_id = created.json()['id']
        self.assertEqual(
            created.json()['components'][0]['material'], self.material.pk)

        payload['components'][0]['quantity'] = 3
        payload['components'][0]['material'] = self.material.pk
        updated = self.client.put(
            f'/api/boms/{bom_id}/', payload, format='json')
        self.assertEqual(updated.status_code, 200, updated.content)
        self.assertEqual(
            updated.json()['components'][0]['material'], self.material.pk)

    def test_generate_ignores_components_without_material(self):
        bom = BOM.objects.create(
            name='Widget BOM', product_code='WGT', version='1',
            status='Approved')
        Component.objects.create(
            bom=bom, name='Steel', part_number='MAT-1', quantity=2,
            unit='kg', unit_cost=Decimal('2.50'), material=self.material)
        Component.objects.create(
            bom=bom, name='Unstocked paint', part_number='PNT-1',
            quantity=5, unit='l', unit_cost=Decimal('1.00'), material=None)

        order = make_order(quantity=10)
        order.product.bom = bom
        order.product.save(update_fields=['bom'])

        response = self.client.post(
            '/api/inventory/requirements/generate/',
            {'production_order': order.pk}, format='json')
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()['created'], 1)
        requirement = OrderMaterial.objects.get(production_order=order)
        self.assertEqual(requirement.material, self.material)
        self.assertEqual(requirement.required_quantity, Decimal('20'))
