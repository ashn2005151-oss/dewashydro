from datetime import date, timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from orders.models import SalesOrder
from rm_monitoring.models import RMItem

User = get_user_model()


class RMMonitoringTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='rm_tester', password='Pass12345')
        self.order = SalesOrder.objects.create(
            sales_order_no='885',
            customer_name='DIESEL LOCOMOTIVE WORKS',
            part_no='P.L.29230044',
            description='SET OF METALLIC PIPE',
            order_qty=1,
        )

    def test_rm_status_calculations(self):
        today = date(2026, 6, 10)
        overdue_item = RMItem.objects.create(
            sales_order=self.order,
            item_name='SS 304 Pipe',
            quantity=Decimal('5.00'),
            unit='Mtr',
            required_date=today - timedelta(days=4),
        )
        self.assertEqual(overdue_item.compute_status(today)['status'], 'Overdue')
        self.assertEqual(overdue_item.compute_status(today)['delay_days'], 4)

        received_item = RMItem.objects.create(
            sales_order=self.order,
            item_name='Braided Wire',
            quantity=Decimal('10.00'),
            unit='Kg',
            required_date=today - timedelta(days=4),
            received_date=today - timedelta(days=5),
        )
        self.assertEqual(received_item.compute_status(today)['status'], 'Received')

    def test_add_and_delete_rm_item_views(self):
        client = Client()
        client.force_login(self.user)
        resp = client.post(
            reverse('rm_monitoring:add', args=[self.order.id]),
            {
                'item_name': 'Flange Ring',
                'quantity': '4',
                'unit': 'Nos',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp.status_code, 200)
        item = RMItem.objects.get(sales_order=self.order)

        list_resp = client.get(reverse('rm_monitoring:list_by_order', args=[self.order.id]))
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(len(list_resp.json()['items']), 1)

        upd_fail = client.post(
            reverse('rm_monitoring:update', args=[item.id]),
            {
                'action_password': 'wrong',
                'item_name': 'Flange Ring Updated',
                'quantity': '6',
                'unit': 'Nos',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(upd_fail.status_code, 403)

        upd_ok = client.post(
            reverse('rm_monitoring:update', args=[item.id]),
            {
                'action_password': 'gfpl@2026',
                'item_name': 'Flange Ring Updated',
                'quantity': '6',
                'unit': 'Nos',
                'received_date': '2026-06-12',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(upd_ok.status_code, 200)
        item.refresh_from_db()
        self.assertEqual(item.item_name, 'Flange Ring Updated')

        del_resp = client.post(
            reverse('rm_monitoring:delete', args=[item.id]),
            {'action_password': 'gfpl@2026'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(del_resp.status_code, 200)
        self.assertEqual(RMItem.objects.count(), 0)
