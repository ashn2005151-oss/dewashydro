from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from security.services import change_action_password, verify_action_password

User = get_user_model()


class SecurityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='sec_tester', password='Pass12345')

    def test_default_password_initializes_and_verifies(self):
        self.assertTrue(verify_action_password('gfpl@2026'))
        self.assertFalse(verify_action_password('wrongpass'))

    def test_change_password_validation_and_update(self):
        ok, _msg = change_action_password('wrong', 'newpass123')
        self.assertFalse(ok)

        ok, _msg = change_action_password('gfpl@2026', '123')
        self.assertFalse(ok)

        ok, _msg = change_action_password('gfpl@2026', 'securePass99')
        self.assertTrue(ok)
        self.assertTrue(verify_action_password('securePass99'))
        self.assertFalse(verify_action_password('gfpl@2026'))

    def test_change_password_endpoint_ajax(self):
        client = Client()
        client.force_login(self.user)
        resp = client.post(
            reverse('security:change_password'),
            {
                'current_password': 'gfpl@2026',
                'new_password': 'updatedPassword1',
                'confirm_password': 'updatedPassword1',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()['ok'])
        self.assertTrue(verify_action_password('updatedPassword1'))
