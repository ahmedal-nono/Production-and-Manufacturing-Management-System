from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from administration.models import Role, User
from work_instructions.models import WorkInstruction, WorkOrder
from workcentre.models import WorkCenter

from .models import (
    ProductionLine,
    ProductionLog,
    ProductionOrder,
    Product,
    Rescheduling,
    Shift,
)


def make_user(role_name='production_manager'):
    role, _ = Role.objects.get_or_create(name=role_name)
    return User.objects.create_user(
        email=f'{role_name}@example.com',
        full_name='Execution User',
        password='secret1234',
        role=role,
    )


class ExecutionFlowTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = make_user()
        self.client.force_authenticate(user=self.user)

        center = WorkCenter.objects.create(
            name='Center A', code='CA-1', location='B1')
        self.line = ProductionLine.objects.create(
            line_name='Line A',
            capacity_limit=100,
            oee_target=90,
            status='Active',
            maintenance_schedule='None',
            preferred_shift='Day',
            units_per_hour=10,
        )
        self.line.work_centers.add(center)
        self.product = Product.objects.create(
            name='Widget',
            sku='W-1',
            category='Other',
            specifications='Spec',
        )
        self.start = timezone.now() + timedelta(hours=1)
        self.end = self.start + timedelta(hours=8)
        self.order = ProductionOrder.objects.create(
            order_name='Order A',
            product=self.product,
            quantity=40,
            start_date=self.start,
            end_date=self.end,
            production_line=self.line,
            priority='Medium',
        )
        self.instruction = WorkInstruction.objects.create(
            title='WI',
            task_steps='Step one\nStep two',
            tools_required='tools',
            materials_required='materials',
            step_description='desc',
            status='Not Started',
        )
        self.work_order = WorkOrder.objects.create(
            name='WO-1',
            quantity_required=40,
            due_date=self.end,
            priority='Medium',
            work_instruction=self.instruction,
            production_line=self.line,
            production_order=self.order,
            status='Released',
        )
        # The default three shifts are seeded by migration; reuse one of them.
        self.shift, _ = Shift.objects.get_or_create(
            name='Day',
            defaults={
                'start_time': '06:00',
                'end_time': '14:00',
                'sequence': 1,
            },
        )

    def test_default_shifts_are_seeded(self):
        names = set(Shift.objects.values_list('name', flat=True))
        self.assertTrue({'Day', 'Evening', 'Night'}.issubset(names))

    def test_reschedule_moves_order_and_open_work_orders(self):
        closed = WorkOrder.objects.create(
            name='WO-closed',
            quantity_required=1,
            due_date=self.end,
            priority='Low',
            work_instruction=self.instruction,
            production_line=self.line,
            production_order=self.order,
            status='Completed',
        )
        new_start = self.start + timedelta(days=1)
        new_end = self.end + timedelta(days=1)

        response = self.client.post('/api/rescheduling/', {
            'production_order': self.order.pk,
            'new_start_time': new_start.isoformat(),
            'new_end_time': new_end.isoformat(),
            'reason_for_rescheduling': 'Other',
            'notes': 'Moved by a day',
        }, format='json')

        self.assertEqual(response.status_code, 201, response.content)
        self.order.refresh_from_db()
        self.work_order.refresh_from_db()
        closed.refresh_from_db()
        self.assertEqual(self.order.start_date, new_start)
        self.assertEqual(self.order.end_date, new_end)
        self.assertEqual(self.work_order.due_date, new_end)
        # Closed work keeps its history untouched.
        self.assertEqual(closed.due_date, self.end)
        self.assertTrue(
            Rescheduling.objects.filter(production_order=self.order).exists())

    def test_reschedule_rejects_end_before_start(self):
        response = self.client.post('/api/rescheduling/', {
            'production_order': self.order.pk,
            'new_start_time': self.end.isoformat(),
            'new_end_time': self.start.isoformat(),
            'reason_for_rescheduling': 'Other',
            'notes': '',
        }, format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertFalse(
            Rescheduling.objects.filter(production_order=self.order).exists())

    def test_production_log_rolls_up_order_and_work_order(self):
        response = self.client.post('/api/production-logs/', {
            'date': timezone.localdate().isoformat(),
            'shift': self.shift.pk,
            'production_line': self.line.pk,
            'production_order': self.order.pk,
            'work_order': self.work_order.pk,
            'quantity_good': 12,
            'quantity_scrapped': 2,
            'quantity_reworked': 1,
            'notes': '',
        }, format='json')

        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(ProductionLog.objects.count(), 1)

        self.order.refresh_from_db()
        self.work_order.refresh_from_db()
        self.assertEqual(self.order.quantity_produced, 12)
        self.assertEqual(self.order.quantity_scrapped, 2)
        self.assertEqual(self.order.quantity_reworked, 1)
        self.assertEqual(self.order.status, 'In Progress')
        self.assertEqual(self.work_order.quantity_completed, 12)
        self.assertEqual(self.work_order.quantity_scrapped, 2)
        self.assertEqual(self.work_order.status, 'In Progress')

    def test_production_log_requires_a_quantity(self):
        response = self.client.post('/api/production-logs/', {
            'date': timezone.localdate().isoformat(),
            'shift': self.shift.pk,
            'production_line': self.line.pk,
            'production_order': self.order.pk,
        }, format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertEqual(ProductionLog.objects.count(), 0)
