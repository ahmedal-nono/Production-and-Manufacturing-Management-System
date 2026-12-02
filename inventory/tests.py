from datetime import timedelta
from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from administration.models import Role, User
from quality_control.models import Inspection
from work_instructions.models import JobCard, WorkOrder
from workflow.models import (
    BOM,
    Component,
    DowntimeEvent,
    ProductionLine,
    ProductionLog,
    ProductionOrder,
    ProductionOrderStage,
    Product,
    Stage,
    Workflow,
)

from .models import (
    Material, OrderMaterial, StockBalance, StockMovement, Warehouse)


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

    def test_operator_cannot_delete_a_movement(self):
        operator = make_user('operator')
        self.client.force_authenticate(user=operator)
        created = self.post(quantity='3').json()
        response = self.client.delete(f"{self.url}{created['id']}/")
        self.assertEqual(response.status_code, 403, response.content)
        self.assertTrue(
            StockMovement.objects.filter(pk=created['id']).exists())
        self.assertEqual(self.balance(), Decimal('3'))

    def test_supervisor_can_delete_a_movement(self):
        supervisor = make_user('supervisor')
        self.client.force_authenticate(user=supervisor)
        created = self.post(quantity='5').json()
        response = self.client.delete(f"{self.url}{created['id']}/")
        self.assertEqual(response.status_code, 204, response.content)
        self.assertFalse(
            StockMovement.objects.filter(pk=created['id']).exists())
        self.assertEqual(self.balance(), Decimal('0'))


class PaginationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(user=make_user())
        self.warehouse = make_warehouse()
        self.materials = []
        for index in range(3):
            material = make_material(
                code=f'MAT-{index}', reorder_point='10')
            StockBalance.objects.create(
                material=material, warehouse=self.warehouse,
                quantity=Decimal('20') if index else Decimal('4'))
            self.materials.append(material)

    def test_page_param_returns_the_envelope(self):
        response = self.client.get(
            '/api/inventory/stock-balances/',
            {'page': 1, 'page_size': 2})
        self.assertEqual(response.status_code, 200, response.content)
        data = response.json()
        self.assertEqual(
            set(data), {'count', 'next', 'previous', 'results'})
        self.assertEqual(data['count'], 3)
        self.assertEqual(len(data['results']), 2)
        self.assertIsNotNone(data['next'])
        self.assertIsNone(data['previous'])

    def test_requests_without_page_keep_the_plain_list(self):
        response = self.client.get('/api/inventory/stock-balances/')
        self.assertEqual(response.status_code, 200, response.content)
        self.assertIsInstance(response.json(), list)
        self.assertEqual(len(response.json()), 3)

    def test_low_stock_filters_combine_with_pagination(self):
        response = self.client.get(
            '/api/inventory/stock-balances/',
            {'low_stock': '1', 'page': 1, 'page_size': 25})
        self.assertEqual(response.status_code, 200, response.content)
        data = response.json()
        self.assertEqual(data['count'], 1)
        self.assertEqual(
            data['results'][0]['material_code'], self.materials[0].code)

        materials = self.client.get(
            '/api/inventory/materials/',
            {'low_stock': '1', 'page': 1, 'page_size': 25})
        self.assertEqual(materials.status_code, 200, materials.content)
        self.assertEqual(materials.json()['count'], 1)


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


class RequirementFixture(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = make_user()
        self.client.force_authenticate(user=self.user)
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

        StockBalance.objects.create(
            material=self.material, warehouse=self.warehouse,
            quantity=Decimal('100'))
        response = self.client.post(
            '/api/inventory/requirements/generate/',
            {'production_order': self.order.pk}, format='json')
        self.assertEqual(response.status_code, 200, response.content)
        self.requirement = OrderMaterial.objects.get(
            production_order=self.order)

    def issue(self, quantity, **extra):
        payload = {
            'warehouse': self.warehouse.pk,
            'quantity': str(quantity),
        }
        payload.update(extra)
        return self.client.post(
            f'/api/inventory/requirements/{self.requirement.pk}/issue/',
            payload, format='json')

    def return_stock(self, quantity, **extra):
        payload = {
            'warehouse': self.warehouse.pk,
            'quantity': str(quantity),
        }
        payload.update(extra)
        return self.client.post(
            f'/api/inventory/requirements/{self.requirement.pk}/return/',
            payload, format='json')


class ReturnStockTests(RequirementFixture):
    def test_return_reduces_issued_and_restores_stock(self):
        self.assertEqual(self.issue(8).status_code, 201)
        response = self.return_stock(3)
        self.assertEqual(response.status_code, 201, response.content)
        data = response.json()
        self.assertEqual(Decimal(data['issued_quantity']), Decimal('5'))
        self.assertEqual(Decimal(data['remaining_quantity']), Decimal('15'))
        balance = StockBalance.objects.get(
            material=self.material, warehouse=self.warehouse)
        self.assertEqual(balance.quantity, Decimal('95'))
        self.assertTrue(self.order.material_movements.filter(
            movement_type='return', quantity=Decimal('3')).exists())

    def test_return_cannot_exceed_issued_quantity(self):
        self.assertEqual(self.issue(4).status_code, 201)
        response = self.return_stock(5)
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('quantity', response.json())
        self.requirement.refresh_from_db()
        self.assertEqual(self.requirement.issued_quantity, Decimal('4'))

    def test_return_rejects_a_stage_from_another_order(self):
        self.assertEqual(self.issue(4).status_code, 201)
        other = make_order()
        foreign_stage = ProductionOrderStage.objects.create(
            production_order=other, stage_name='Other', sequence=1)
        response = self.return_stock(1, stage_execution=foreign_stage.pk)
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('stage_execution', response.json())


class OverIssueTests(RequirementFixture):
    def test_issue_above_requirement_is_blocked_by_default(self):
        response = self.issue(21)
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('quantity', response.json())
        self.requirement.refresh_from_db()
        self.assertEqual(self.requirement.issued_quantity, Decimal('0'))

    def test_exact_remaining_quantity_is_allowed(self):
        response = self.issue(20)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(
            Decimal(response.json()['remaining_quantity']), Decimal('0'))

    def test_manager_can_authorise_an_over_issue(self):
        response = self.issue(21, allow_over_issue=True)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(
            Decimal(response.json()['issued_quantity']), Decimal('21'))

    def test_planner_cannot_authorise_an_over_issue(self):
        planner = make_user('production_planner')
        self.client.force_authenticate(user=planner)
        response = self.issue(21, allow_over_issue=True)
        self.assertEqual(response.status_code, 400, response.content)
        self.requirement.refresh_from_db()
        self.assertEqual(self.requirement.issued_quantity, Decimal('0'))


class TransferTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(user=make_user())
        self.material = make_material()
        self.source = make_warehouse('MAIN')
        self.destination = Warehouse.objects.create(
            name='Line store', name_ar='مخزن الخط', code='LINE')
        StockBalance.objects.create(
            material=self.material, warehouse=self.source,
            quantity=Decimal('100'))

    def transfer(self, quantity, **extra):
        payload = {
            'material': self.material.pk,
            'from_warehouse': self.source.pk,
            'to_warehouse': self.destination.pk,
            'quantity': str(quantity),
        }
        payload.update(extra)
        return self.client.post(
            '/api/inventory/transfers/', payload, format='json')

    def balance(self, warehouse):
        return StockBalance.objects.get(
            material=self.material, warehouse=warehouse).quantity

    def test_transfer_moves_stock_and_links_both_legs(self):
        response = self.transfer(30)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(self.balance(self.source), Decimal('70'))
        self.assertEqual(self.balance(self.destination), Decimal('30'))
        group = response.json()['transfer_group']
        self.assertEqual(
            StockMovement.objects.filter(transfer_group=group).count(), 2)

    def test_transfer_rejects_the_same_warehouse(self):
        response = self.transfer(5, to_warehouse=self.source.pk)
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('to_warehouse', response.json())

    def test_transfer_rejects_insufficient_stock_without_partial_move(self):
        response = self.transfer(500)
        self.assertEqual(response.status_code, 400, response.content)
        self.assertEqual(self.balance(self.source), Decimal('100'))
        self.assertFalse(StockBalance.objects.filter(
            material=self.material, warehouse=self.destination).exists())

    def test_deleting_one_leg_deletes_and_reverses_the_pair(self):
        response = self.transfer(25)
        self.assertEqual(response.status_code, 201, response.content)
        group = response.json()['transfer_group']
        movement = StockMovement.objects.filter(
            transfer_group=group, warehouse=self.source).get()

        delete = self.client.delete(
            f'/api/inventory/stock-movements/{movement.pk}/')
        self.assertEqual(delete.status_code, 204, delete.content)
        self.assertFalse(
            StockMovement.objects.filter(transfer_group=group).exists())
        self.assertEqual(self.balance(self.source), Decimal('100'))
        self.assertEqual(self.balance(self.destination), Decimal('0'))


class StocktakeTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(user=make_user())
        self.material = make_material()
        self.warehouse = make_warehouse()
        self.balance = StockBalance.objects.create(
            material=self.material, warehouse=self.warehouse,
            quantity=Decimal('50'))

    def stocktake(self, counted, **extra):
        payload = {
            'material': self.material.pk,
            'warehouse': self.warehouse.pk,
            'counted_quantity': str(counted),
        }
        payload.update(extra)
        return self.client.post(
            '/api/inventory/stocktakes/', payload, format='json')

    def test_negative_difference_posts_a_downward_adjustment(self):
        response = self.stocktake(45)
        self.assertEqual(response.status_code, 201, response.content)
        data = response.json()
        self.assertEqual(Decimal(data['difference']), Decimal('-5'))
        self.assertEqual(data['movement']['movement_type'], 'adjustment')
        self.assertEqual(
            Decimal(data['movement']['quantity']), Decimal('-5'))
        self.balance.refresh_from_db()
        self.assertEqual(self.balance.quantity, Decimal('45'))

    def test_positive_difference_posts_an_upward_adjustment(self):
        response = self.stocktake(60)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(Decimal(response.json()['difference']), Decimal('10'))
        self.balance.refresh_from_db()
        self.assertEqual(self.balance.quantity, Decimal('60'))

    def test_matching_count_posts_no_movement(self):
        response = self.stocktake(50)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertIsNone(response.json()['movement'])
        self.assertFalse(self.material.movements.exists())

    def test_stocktake_rejects_a_negative_count(self):
        response = self.stocktake(-1)
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('counted_quantity', response.json())

    def test_operator_cannot_post_a_stocktake(self):
        self.client.force_authenticate(user=make_user('operator'))
        response = self.stocktake(50)
        self.assertEqual(response.status_code, 403, response.content)

    def test_counting_an_untracked_material_creates_the_balance(self):
        other = make_material(code='MAT-2')
        response = self.client.post(
            '/api/inventory/stocktakes/',
            {
                'material': other.pk,
                'warehouse': self.warehouse.pk,
                'counted_quantity': '3',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(
            StockBalance.objects.get(
                material=other, warehouse=self.warehouse).quantity,
            Decimal('3'))


class SeedBaseCommandTests(TestCase):
    def run_seed(self, *args):
        return call_command('seed_base', *args, stdout=StringIO())

    def test_seed_without_demo_only_creates_main_warehouse(self):
        self.run_seed()
        self.run_seed()
        self.assertEqual(
            list(Warehouse.objects.values_list('code', flat=True)), ['MAIN'])
        self.assertFalse(Material.objects.exists())
        self.assertFalse(BOM.objects.exists())
        self.assertFalse(ProductionOrder.objects.exists())

    def test_demo_seed_is_idempotent(self):
        self.run_seed('--demo')
        self.run_seed('--demo')

        self.assertEqual(Warehouse.objects.count(), 1)
        self.assertEqual(Material.objects.count(), 2)
        self.assertEqual(BOM.objects.count(), 1)
        self.assertEqual(Component.objects.count(), 2)
        self.assertEqual(Product.objects.count(), 1)
        self.assertEqual(Workflow.objects.count(), 1)
        self.assertEqual(Stage.objects.count(), 1)
        self.assertEqual(ProductionLine.objects.count(), 1)
        self.assertEqual(ProductionOrder.objects.count(), 1)
        self.assertEqual(
            ProductionOrderStage.objects.filter(
                production_order__order_number='PO-DEMO-0001').count(), 1)

        # Opening stock is posted once, so the balances stay stable.
        self.assertEqual(StockMovement.objects.count(), 2)
        self.assertEqual(
            StockBalance.objects.get(material__code='MAT-STEEL').quantity,
            Decimal('200'))
        self.assertEqual(
            StockBalance.objects.get(material__code='MAT-BOLT').quantity,
            Decimal('50'))

    def test_seed_repairs_corrupted_arabic_labels(self):
        self.run_seed('--demo')
        Warehouse.objects.filter(code='MAIN').update(
            name_ar='?????? ???????', location_ar='')
        Material.objects.filter(code='MAT-STEEL').update(name_ar='????? ?????')
        Product.objects.filter(name='Steel frame').update(name_ar='???? ??????')
        ProductionLine.objects.filter(
            line_name='Assembly line 1').update(
            line_name_ar='?? ??????? 1', maintenance_schedule_ar='')
        BOM.objects.filter(name='Steel frame BOM').update(name_ar='')
        Component.objects.filter(part_number='MAT-BOLT').update(name_ar='')
        StockMovement.objects.filter(reference='SEED-OPENING').update(
            notes_ar='')

        self.run_seed('--demo')

        self.assertEqual(
            Warehouse.objects.get(code='MAIN').name_ar, 'المخزن الرئيسي')
        self.assertEqual(
            Warehouse.objects.get(code='MAIN').location_ar, 'المصنع الرئيسي')
        self.assertEqual(
            Material.objects.get(code='MAT-STEEL').name_ar, 'لوح فولاذي')
        self.assertEqual(
            Product.objects.get(name='Steel frame').name_ar, 'هيكل فولاذي')
        self.assertEqual(
            ProductionLine.objects.get(
                line_name='Assembly line 1').line_name_ar, 'خط التجميع 1')
        self.assertEqual(
            ProductionLine.objects.get(
                line_name='Assembly line 1').maintenance_schedule_ar, 'شهري')
        self.assertEqual(
            BOM.objects.get(name='Steel frame BOM').name_ar,
            'تركيبة هيكل فولاذي')
        self.assertEqual(
            Component.objects.get(part_number='MAT-BOLT').name_ar,
            'برغي سداسي M8')
        for movement in StockMovement.objects.filter(reference='SEED-OPENING'):
            self.assertEqual(
                movement.notes_ar,
                'رصيد افتتاحي أُنشئ بواسطة seed_base --demo.')


class SeedFeedDemoCommandTests(TestCase):
    end_date = '2026-11-30'

    def run_seed(self, *args):
        return call_command(
            'seed_feed_demo', '--days', '2', '--end-date', self.end_date,
            *args, stdout=StringIO())

    def test_seed_builds_feed_master_data_and_month(self):
        self.run_seed()

        self.assertEqual(
            Warehouse.objects.filter(code__startswith='FF-').count(), 3)
        self.assertEqual(
            Material.objects.filter(code__startswith='FF-').count(), 19)
        self.assertEqual(
            Product.objects.filter(sku__startswith='FG-FF-').count(), 10)
        self.assertEqual(
            BOM.objects.filter(product_code__startswith='FG-FF-').count(), 10)
        self.assertEqual(
            ProductionLine.objects.filter(
                line_name__startswith='FF ').count(), 3)
        self.assertEqual(
            ProductionOrder.objects.filter(
                order_number__startswith='FF-').count(), 6)
        self.assertEqual(
            ProductionOrder.objects.filter(
                status='Completed').count(), 5)
        self.assertTrue(ProductionLog.objects.exists())
        self.assertTrue(WorkOrder.objects.exists())
        self.assertTrue(JobCard.objects.exists())
        self.assertTrue(Inspection.objects.exists())
        self.assertTrue(DowntimeEvent.objects.exists())

        # Every finished product carries a full recipe.
        for bom in BOM.objects.filter(product_code__startswith='FG-FF-'):
            self.assertGreaterEqual(bom.components.count(), 10)

        # No Arabic label is left empty or replaced by question marks.
        for model in (Warehouse, Material, Product, BOM, Component,
                      ProductionLine, ProductionOrder, Inspection,
                      WorkOrder, JobCard):
            for obj in model.objects.all():
                for field in obj._meta.get_fields():
                    if not field.name.endswith('_ar'):
                        continue
                    value = getattr(obj, field.name, '') or ''
                    self.assertNotIn(
                        '?', value,
                        f'{model.__name__} {obj.pk} {field.name}')

        # Stock balances always equal the signed movement history.
        for material in Material.objects.filter(code__startswith='FF-'):
            balance = sum(
                StockBalance.objects.filter(material=material)
                .values_list('quantity', flat=True), Decimal('0'))
            history = sum(
                (movement.signed_quantity for movement in
                 StockMovement.objects.filter(material=material)),
                Decimal('0'))
            self.assertEqual(balance, history, material.code)
            self.assertGreaterEqual(balance, 0, material.code)

    def test_seed_is_idempotent_and_resettable(self):
        self.run_seed()
        counts = (
            ProductionOrder.objects.count(),
            ProductionLog.objects.count(),
            StockMovement.objects.count(),
            Inspection.objects.count(),
        )
        self.run_seed()
        self.assertEqual(
            counts,
            (
                ProductionOrder.objects.count(),
                ProductionLog.objects.count(),
                StockMovement.objects.count(),
                Inspection.objects.count(),
            ),
        )

        self.run_seed('--reset')
        self.assertEqual(
            counts,
            (
                ProductionOrder.objects.count(),
                ProductionLog.objects.count(),
                StockMovement.objects.count(),
                Inspection.objects.count(),
            ),
        )
        self.assertEqual(
            ProductionOrder.objects.filter(
                order_number__startswith='FF-').count(), 6)
