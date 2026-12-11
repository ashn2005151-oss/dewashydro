from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from orders.calculations import compute_overall_metrics, compute_stage_metrics
from orders.forms import SalesOrderForm
from orders.models import SalesOrder

User = get_user_model()


class OrdersCalculationAndValidationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='order_tester', password='Pass12345')
    def test_stage_metrics_calculations(self):
        today = date(2026, 6, 10)
        self.assertEqual(compute_stage_metrics(None, None, today)['status'], 'Target Pending')

        on_time = compute_stage_metrics(date(2026, 6, 10), date(2026, 6, 9), today)
        self.assertEqual(on_time['status'], 'Completed')
        self.assertEqual(on_time['delay_days'], 0)

        delayed_actual = compute_stage_metrics(date(2026, 6, 5), date(2026, 6, 9), today)
        self.assertEqual(delayed_actual['status'], 'Delayed')
        self.assertEqual(delayed_actual['delay_days'], 4)

        overdue_pending = compute_stage_metrics(date(2026, 6, 6), None, today)
        self.assertEqual(overdue_pending['status'], 'Delayed')
        self.assertEqual(overdue_pending['delay_days'], 4)

    def test_overall_metrics_statuses(self):
        today = date(2026, 6, 10)
        o_missing = SalesOrder(sales_order_no='101', customer_name='CUST A', part_no='P1', description='Desc')
        self.assertEqual(compute_overall_metrics(o_missing, today)['overall_status'], 'Customer Date Missing')

        o_risk = SalesOrder(
            sales_order_no='102', customer_name='CUST A', part_no='P2', description='Desc',
            customer_req_dispatch_date=today - timedelta(days=3),
        )
        m_risk = compute_overall_metrics(o_risk, today)
        self.assertEqual(m_risk['overall_status'], 'At Risk - Date Passed')
        self.assertEqual(m_risk['overall_delay_days'], 3)

        o_crit = SalesOrder(
            sales_order_no='103', customer_name='CUST A', part_no='P3', description='Desc',
            customer_req_dispatch_date=today + timedelta(days=5),
        )
        self.assertEqual(compute_overall_metrics(o_crit, today)['overall_status'], 'Critical - Due Soon')

        o_prog = SalesOrder(
            sales_order_no='104', customer_name='CUST A', part_no='P4', description='Desc',
            customer_req_dispatch_date=today + timedelta(days=15),
        )
        self.assertEqual(compute_overall_metrics(o_prog, today)['overall_status'], 'In Progress')

        o_late = SalesOrder(
            sales_order_no='105', customer_name='CUST A', part_no='P5', description='Desc',
            customer_req_dispatch_date=date(2026, 6, 5),
            actual_dispatch_date=date(2026, 6, 8),
        )
        m_late = compute_overall_metrics(o_late, today)
        self.assertEqual(m_late['overall_status'], 'Dispatched Late')
        self.assertEqual(m_late['overall_delay_days'], 3)

    def test_sales_order_form_validation(self):
        bad_form = SalesOrderForm({
            'sales_order_no': '   ',
            'customer_name': 'A',
            'part_no': 'P-1',
            'description': 'Test',
            'order_qty': 0,
        })
        self.assertFalse(bad_form.is_valid())
        self.assertIn('sales_order_no', bad_form.errors)
        self.assertIn('customer_name', bad_form.errors)
        self.assertIn('order_qty', bad_form.errors)

        bad_dates = SalesOrderForm({
            'sales_order_no': '915',
            'customer_name': 'CHITTRANJAN RAILWAY',
            'part_no': 'PL NO 29610400',
            'description': 'METALLIC HOSE',
            'order_qty': 2,
            'order_date': '2026-06-10',
            'bom_actual_date': '2026-06-01',
        })
        self.assertFalse(bad_dates.is_valid())
        self.assertIn('bom_actual_date', bad_dates.errors)

    def test_create_edit_delete_order_views(self):
        client = Client()
        client.force_login(self.user)
        # Create without password
        resp = client.post(
            reverse('orders:create'),
            {
                'sales_order_no': '915',
                'customer_name': 'CHITTRANJAN RAILWAY',
                'customer_po_ref': '3231355103072',
                'part_no': 'PL NO 29610400',
                'description': 'SET OF METALLIC HOSE',
                'order_qty': 2,
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp.status_code, 200)
        order = SalesOrder.objects.get(sales_order_no='915')

        # Edit fails with wrong password
        resp_fail = client.post(
            reverse('orders:edit', args=[order.id]),
            {
                'action_password': 'wrong',
                'sales_order_no': '915',
                'customer_name': 'CHITTRANJAN RAILWAY',
                'part_no': 'PL NO 29610400',
                'description': 'UPDATED HOSE',
                'order_qty': 3,
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp_fail.status_code, 403)

        # Edit succeeds with correct password
        resp_ok = client.post(
            reverse('orders:edit', args=[order.id]),
            {
                'action_password': 'gfpl@2026',
                'sales_order_no': '915',
                'customer_name': 'CHITTRANJAN RAILWAY',
                'part_no': 'PL NO 29610400',
                'description': 'UPDATED HOSE',
                'order_qty': 3,
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp_ok.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.description, 'UPDATED HOSE')

        # Delete requires password
        resp_del = client.post(
            reverse('orders:delete', args=[order.id]),
            {'action_password': 'gfpl@2026'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp_del.status_code, 200)
        self.assertEqual(SalesOrder.objects.count(), 0)

    def test_order_detail_page_and_clear_all(self):
        order = SalesOrder.objects.create(
            sales_order_no='701',
            customer_name='FEBRA',
            part_no='PART-701',
            description='Hydraulic Assembly',
            order_qty=4,
        )
        client = Client()
        client.force_login(self.user)
        detail_resp = client.get(reverse('orders:detail', args=[order.id]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'Sales Order #701')

        fail_clear = client.post(
            reverse('orders:clear_all'),
            {'action_password': 'bad'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(fail_clear.status_code, 403)
        self.assertEqual(SalesOrder.objects.count(), 1)

        ok_clear = client.post(
            reverse('orders:clear_all'),
            {'action_password': 'gfpl@2026'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(ok_clear.status_code, 200)
        self.assertEqual(SalesOrder.objects.count(), 0)
