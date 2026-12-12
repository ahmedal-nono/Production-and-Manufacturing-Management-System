from django.test import TestCase
from rest_framework.test import APIClient

from administration.models import ActivityLog, User, Role
from workflow.models import Product, Stage, Workflow
from .models import Machine, MachineLevelChange, WorkCenter, Workstation, Maintenance


def make_user(role_name='production_manager'):
    role, _ = Role.objects.get_or_create(name=role_name)
    return User.objects.create_user(
        email=f'{role_name}@example.com',
        full_name='Test User',
        password='secret1234',
        role=role,
    )


class WorkstationApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(user=make_user())
        self.center = WorkCenter.objects.create(
            name='Center A', code='CA-1', location='B1')
        self.station = Workstation.objects.create(
            name='Station 1',
            status='Active',
            capacity=3,
            description='desc',
            work_center=self.center,
            machines=['M1'],
            tools=['T1'],
        )

    def test_list_workstations(self):
        response = self.client.get('/api/workcentre/workstations/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['work_center'], self.center.pk)

    def test_create_without_work_center(self):
        response = self.client.post('/api/workcentre/workstations/', {
            'name': 'Station 2',
            'status': 'Active',
            'capacity': 1,
            'description': '',
            'machines': [],
            'tools': [],
            'work_center': '',
        }, format='json')
        self.assertEqual(response.status_code, 201, response.content)
        station = Workstation.objects.get(name='Station 2')
        self.assertIsNone(station.work_center)

    def test_create_with_work_center(self):
        response = self.client.post('/api/workcentre/workstations/', {
            'name': 'Station 3',
            'status': 'Active',
            'capacity': 1,
            'description': '',
            'machines': [],
            'tools': [],
            'work_center': self.center.pk,
        }, format='json')
        self.assertEqual(response.status_code, 201, response.content)

    def test_full_update(self):
        response = self.client.put(
            f'/api/workcentre/workstations/{self.station.pk}/',
            {
                'name': 'Station 1 renamed',
                'status': 'Inactive',
                'capacity': 5,
                'description': 'new',
                'machines': ['M1', 'M2'],
                'tools': ['T1'],
                'work_center': self.center.pk,
            },
            format='json',
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.station.refresh_from_db()
        self.assertEqual(self.station.name, 'Station 1 renamed')
        self.assertEqual(self.station.status, 'Inactive')

    def test_partial_update(self):
        response = self.client.patch(
            f'/api/workcentre/workstations/{self.station.pk}/',
            {'capacity': 9},
            format='json',
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.station.refresh_from_db()
        self.assertEqual(self.station.capacity, 9)

    def test_delete(self):
        response = self.client.delete(
            f'/api/workcentre/workstations/{self.station.pk}/')
        self.assertEqual(response.status_code, 204)
        self.assertEqual(Workstation.objects.count(), 0)

    def test_custom_action(self):
        response = self.client.get(
            f'/api/workcentre/workstations/{self.station.pk}/custom_action/')
        self.assertEqual(response.status_code, 200, response.content)

    def test_custom_action_missing_station(self):
        response = self.client.get(
            '/api/workcentre/workstations/999999/custom_action/')
        self.assertEqual(response.status_code, 404)

    def test_maintenance_crud(self):
        response = self.client.post('/api/workcentre/maintenances/', {
            'workstation': self.station.pk,
            'maintenance_date': '2026-01-15',
            'maintenance_time': '10:00:00',
            'recurrence': 'Monthly',
            'description': 'lubricate',
            'assigned_staff': [],
        }, format='json')
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(Maintenance.objects.count(), 1)

    def test_requires_authentication(self):
        anonymous = APIClient()
        self.assertEqual(anonymous.get('/api/workcentre/workcenters/').status_code, 401)

    def test_operator_cannot_write(self):
        self.client.force_authenticate(user=make_user('operator'))
        response = self.client.post('/api/workcentre/workcenters/', {
            'name': 'Nope', 'code': 'NOPE-1', 'location': 'X',
        }, format='json')
        self.assertEqual(response.status_code, 403)


class MachineRegistryTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(user=make_user())
        self.center = WorkCenter.objects.create(
            name='Center A', code='CA-1', location='B1')

    def payload(self, code='M-1', level='L0'):
        return {
            'code': code,
            'name': 'Machine 1',
            'name_ar': 'آلة',
            'work_center': self.center.pk,
            'category': 'mill',
            'automation_level': level,
            'protocol': 'opcua',
        }

    def test_create_machine(self):
        response = self.client.post(
            '/api/workcentre/machines/', self.payload(), format='json')
        self.assertEqual(response.status_code, 201, response.content)
        machine = Machine.objects.get(code='M-1')
        self.assertEqual(machine.automation_level, 'L0')
        self.assertEqual(machine.created_by.email,
                         'production_manager@example.com')

    def test_operator_cannot_create_machine(self):
        self.client.force_authenticate(user=make_user('operator'))
        response = self.client.post(
            '/api/workcentre/machines/', self.payload(), format='json')
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Machine.objects.exists())

    def test_admin_can_create_machine(self):
        self.client.force_authenticate(user=make_user('admin'))
        response = self.client.post(
            '/api/workcentre/machines/', self.payload(), format='json')
        self.assertEqual(response.status_code, 201, response.content)

    def test_list_filters_by_level(self):
        Machine.objects.create(
            code='M-L0', name='Manual', work_center=self.center)
        Machine.objects.create(
            code='M-L2', name='Monitored', work_center=self.center,
            automation_level='L2')
        response = self.client.get(
            '/api/workcentre/machines/?automation_level=L2')
        self.assertEqual(response.status_code, 200)
        rows = response.json()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['code'], 'M-L2')

    def test_machine_list_query_count_is_constant(self):
        for index in range(8):
            Machine.objects.create(
                code=f'M-{index}', name=f'Machine {index}',
                work_center=self.center)
        with self.assertNumQueries(1):
            response = self.client.get('/api/workcentre/machines/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 8)


class MachineLevelTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.manager = make_user('production_manager')
        self.client.force_authenticate(user=self.manager)
        self.center = WorkCenter.objects.create(
            name='Center A', code='CA-1', location='B1')
        self.machine = Machine.objects.create(
            code='M-1', name='Machine', work_center=self.center)

    def set_level(self, level, reason=''):
        return self.client.post(
            f'/api/workcentre/machines/{self.machine.pk}/set_level/',
            {'level': level, 'reason': reason}, format='json')

    def test_change_level_creates_history(self):
        response = self.set_level('L2', 'PLC connected')
        self.assertEqual(response.status_code, 200, response.content)
        self.machine.refresh_from_db()
        self.assertEqual(self.machine.automation_level, 'L2')
        change = MachineLevelChange.objects.get()
        self.assertEqual((change.from_level, change.to_level), ('L0', 'L2'))
        self.assertEqual(change.changed_by, self.manager)
        self.assertTrue(ActivityLog.objects.filter(
            model='machine', object_id=str(self.machine.pk)).exists())

    def test_operator_cannot_change_level(self):
        self.client.force_authenticate(user=make_user('operator'))
        response = self.set_level('L3')
        self.assertEqual(response.status_code, 403)
        self.machine.refresh_from_db()
        self.assertEqual(self.machine.automation_level, 'L0')
        self.assertFalse(MachineLevelChange.objects.exists())

    def test_admin_can_change_level(self):
        self.client.force_authenticate(user=make_user('admin'))
        response = self.set_level('L4')
        self.assertEqual(response.status_code, 200, response.content)
        self.machine.refresh_from_db()
        self.assertEqual(self.machine.automation_level, 'L4')

    def test_invalid_level_is_rejected(self):
        response = self.set_level('L9')
        self.assertEqual(response.status_code, 400)
        self.assertFalse(MachineLevelChange.objects.exists())

    def test_same_level_does_not_create_history(self):
        response = self.set_level('L0')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(MachineLevelChange.objects.exists())

    def test_history_endpoint(self):
        self.set_level('L2')
        response = self.client.get(
            f'/api/workcentre/machines/{self.machine.pk}/history/')
        self.assertEqual(response.status_code, 200)
        rows = response.json()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['to_level'], 'L2')
        self.assertEqual(rows[0]['changed_by_name'], 'Test User')

    def test_state_endpoint(self):
        self.set_level('L3')
        response = self.client.get(
            f'/api/workcentre/machines/{self.machine.pk}/state/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['automation_level'], 'L3')
        self.assertTrue(data['can_control_stage'])
        self.assertTrue(data['is_integrated'])
        self.assertEqual(data['last_level_change']['to_level'], 'L3')
        self.assertEqual(data['stages'], [])

    def test_bind_stages(self):
        product = Product.objects.create(
            name='Widget', sku='W-1', category='Other', specifications='Spec')
        workflow = Workflow.objects.create(
            name='WF', description='desc', product=product)
        stage = Stage.objects.create(
            name='Grinding', description='desc', duration=10,
            workflow=workflow)
        response = self.client.post(
            f'/api/workcentre/machines/{self.machine.pk}/bind_stages/',
            {'stage_ids': [stage.pk]}, format='json')
        self.assertEqual(response.status_code, 200, response.content)
        stage.refresh_from_db()
        self.assertEqual(stage.machine, self.machine)
        self.assertEqual(response.json()['stages'][0]['id'], stage.pk)

        # Unbinding: an empty list releases the stage.
        response = self.client.post(
            f'/api/workcentre/machines/{self.machine.pk}/bind_stages/',
            {'stage_ids': []}, format='json')
        self.assertEqual(response.status_code, 200)
        stage.refresh_from_db()
        self.assertIsNone(stage.machine)
