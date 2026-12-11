from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from orders.models import SalesOrder

User = get_user_model()


class DashboardTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='dash_tester', password='Pass12345')
        today = timezone.localdate()
        SalesOrder.objects.create(
            sales_order_no='64',
            customer_name='POLYCAB INDIA LIMITED',
            customer_po_ref='PO 26-27/196',
            part_no='17350943',
            description='BRAIDES HOSE EXP 10/17 ST',
            order_date=today - timedelta(days=20),
            customer_req_dispatch_date=today - timedelta(days=10),
        )
        SalesOrder.objects.create(
            sales_order_no='406',
            customer_name='DIESEL LOCOMOTIVE WORKS',
            customer_po_ref='PO 26-27/1027',
            part_no='PL NO: 29230044',
            description='SET OF METALLIC PIPE',
            order_date=today - timedelta(days=5),
            customer_req_dispatch_date=today + timedelta(days=20),
            bom_target_date=today + timedelta(days=2),
            bom_actual_date=today,
        )

    def test_overall_and_analytics_dashboard_render_with_sidebar(self):
        client = Client()
        client.force_login(self.user)
        resp = client.get(reverse('dashboard:overall'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'GFPL | Sales Order End-to-End Monitoring')
        self.assertContains(resp, 'Overall')
        self.assertContains(resp, 'Dashboard')
        self.assertContains(resp, 'Profile Management')
        self.assertContains(resp, 'POLYCAB INDIA LIMITED')
        self.assertContains(resp, 'DIESEL LOCOMOTIVE WORKS')

        resp_filtered = client.get(reverse('dashboard:overall'), {'q': 'POLYCAB'})
        self.assertEqual(resp_filtered.status_code, 200)
        self.assertContains(resp_filtered, '17350943')
        self.assertNotContains(resp_filtered, '406')

        resp_stage = client.get(reverse('dashboard:overall'), {'stage_status': 'Completed', 'per_page': 'all'})
        self.assertEqual(resp_stage.status_code, 200)
        self.assertContains(resp_stage, '406')
        self.assertNotContains(resp_stage, '17350943')

        analytics_resp = client.get(reverse('dashboard:analytics'))
        self.assertEqual(analytics_resp.status_code, 200)
        self.assertContains(analytics_resp, 'GFPL | Executive Analytics Dashboard')
        self.assertContains(analytics_resp, 'chartsPayloadData')

    def test_admin_panel_is_disabled(self):
        client = Client()
        client.force_login(self.user)
        resp = client.get('/admin/')
        self.assertEqual(resp.status_code, 404)
