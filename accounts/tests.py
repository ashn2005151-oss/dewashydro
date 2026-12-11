from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import LoginActivity, UserProfile

User = get_user_model()


class AccountsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='operator1',
            email='op1@gfpl.local',
            password='SecretPass123',
            first_name='Rakesh',
            last_name='Sharma',
        )
        self.profile = UserProfile.objects.create(
            user=self.user,
            department='Planning',
            designation='Engineer',
        )

    def test_unauthenticated_redirects_to_login(self):
        client = Client()
        resp = client.get(reverse('dashboard:overall'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/accounts/login/', resp['Location'])

    def test_login_and_logout_record_timestamps_and_activity(self):
        client = Client()
        resp_login = client.post(
            reverse('accounts:login'),
            {'username': 'operator1', 'password': 'SecretPass123'},
        )
        self.assertEqual(resp_login.status_code, 302)
        self.user.refresh_from_db()
        self.assertIsNotNone(self.user.last_login)
        self.assertTrue(
            LoginActivity.objects.filter(user=self.user, event_type=LoginActivity.EVENT_LOGIN).exists()
        )

        resp_logout = client.post(reverse('accounts:logout'))
        self.assertEqual(resp_logout.status_code, 302)
        self.profile.refresh_from_db()
        self.assertIsNotNone(self.profile.last_logout_at)
        self.assertTrue(
            LoginActivity.objects.filter(user=self.user, event_type=LoginActivity.EVENT_LOGOUT).exists()
        )

    def test_register_and_profile_update_and_password_change(self):
        client = Client()
        reg_resp = client.post(
            reverse('accounts:register'),
            {
                'username': 'neha.patel',
                'first_name': 'Neha',
                'last_name': 'Patel',
                'email': 'neha@gfpl.local',
                'department': 'Quality',
                'designation': 'QA Lead',
                'phone': '+91 9876543210',
                'password': 'StrongPass99',
                'confirm_password': 'StrongPass99',
            },
        )
        self.assertEqual(reg_resp.status_code, 302)
        new_user = User.objects.get(username='neha.patel')

        prof_page = client.get(reverse('accounts:profile'))
        self.assertEqual(prof_page.status_code, 200)
        self.assertContains(prof_page, 'Recent Login &amp; Logout History')

        upd_resp = client.post(
            reverse('accounts:profile'),
            {
                'first_name': 'Neha',
                'last_name': 'Verma',
                'email': 'neha.verma@gfpl.local',
                'department': 'Production',
                'designation': 'Manager',
                'phone': '9876500000',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(upd_resp.status_code, 200)
        new_user.refresh_from_db()
        self.assertEqual(new_user.last_name, 'Verma')

        pwd_resp = client.post(
            reverse('accounts:change_password'),
            {
                'current_password': 'StrongPass99',
                'new_password': 'NewStrongPass88',
                'confirm_password': 'NewStrongPass88',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(pwd_resp.status_code, 200)
        new_user.refresh_from_db()
        self.assertTrue(new_user.check_password('NewStrongPass88'))
