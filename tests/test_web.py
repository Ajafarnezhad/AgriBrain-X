import unittest

from agribrain.web import create_app


class ApiTests(unittest.TestCase):
    def setUp(self):
        app = create_app()
        app.testing = True
        self.client = app.test_client()

    def test_dashboard_and_assets(self):
        self.assertIn(b'Field Intelligence Studio', self.client.get('/').data)
        for path in ('app.css', 'dashboard.js', 'charts.js', 'field.svg', 'icons.svg', 'brand.svg'):
            with self.client.get(f'/static/{path}') as response:
                self.assertEqual(response.status_code, 200)

    def test_health_and_all_views(self):
        self.assertEqual(self.client.get('/api/health').get_json(), {'status': 'ok', 'engine': 'demo'})
        data = self.client.post('/api/analyze', json={'rain': True}).get_json()
        self.assertEqual(data['angle'], 75)
        data = self.client.post('/api/seasonal', json={'years': 25, 'seed': 7}).get_json()
        self.assertEqual(len(data['months']), 300)
        data = self.client.post('/api/project', json={'years': 1}).get_json()
        self.assertEqual(len(data['series']), 2)

    def test_invalid_inputs_are_json_errors(self):
        invalid = {'analyze': [{'sun': '0.5'}, {'sun': float('nan')}, {'rain': 1}, {'duration': 0}],
                   'seasonal': [{'years': 1.5}, {'seed': -1}], 'project': [{'panels': True}, {'panels': 100001}]}
        for route, requests in invalid.items():
            for body in requests + [[]]:
                with self.subTest(route=route, body=body):
                    response = self.client.post(f'/api/{route}', json=body)
                    self.assertEqual(response.status_code, 400)
                    self.assertIn('error', response.get_json())

    def test_bad_media_and_oversized_body(self):
        self.assertEqual(self.client.post('/api/project', data='[]').status_code, 400)
        self.assertEqual(self.client.post('/api/project', data='[', content_type='application/json').status_code, 400)
        response = self.client.post('/api/project', json={'extra': 'x' * 20000})
        self.assertEqual(response.status_code, 413)
        self.assertIn('error', response.get_json())
