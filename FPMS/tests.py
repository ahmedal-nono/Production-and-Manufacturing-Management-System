from django.test import TestCase


class HealthCheckTests(TestCase):
    def test_health_answers_with_and_without_a_trailing_slash(self):
        for path in ('/health', '/health/'):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, path)
            self.assertEqual(
                response.json(), {'status': 'ok', 'database': 'ok'})

    def test_health_needs_no_authentication(self):
        response = self.client.get('/health/')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('login', response.json())
