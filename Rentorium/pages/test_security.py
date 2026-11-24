from django.test import TestCase


class SecurityHeaderTests(TestCase):
    def test_pages_send_a_content_security_policy(self):
        response = self.client.get('/')
        policy = response.headers.get('Content-Security-Policy', '')
        self.assertIn("frame-ancestors 'none'", policy)
        self.assertIn("object-src 'none'", policy)
        self.assertNotIn('*', policy.replace('https://*.tile.openstreetmap.org', ''))

    def test_pages_send_a_referrer_and_permissions_policy(self):
        response = self.client.get('/')
        self.assertEqual(response.headers.get('Referrer-Policy'), 'same-origin')
        self.assertIn('camera=()', response.headers.get('Permissions-Policy', ''))
