import json
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.urls import reverse

from orders.models import SalesOrder
from excel_sync.xlsx_utils import build_xlsx_workbook, read_xlsx_rows

User = get_user_model()


class ExcelSyncTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='excel_tester', password='Pass12345')

    def test_xlsx_roundtrip_and_upload_validation(self):
        xlsx_bytes = build_xlsx_workbook([
            (
                'Tracker',
                ['Sales Order No.', 'Customer Name', 'Customer PO/Ref.', 'Part No.', 'Description', 'Order Qty', 'Order Date', 'Customer Required Dispatch Date'],
                [
                    ['915', 'CHITTRANJAN RAILWAY', '3231355103072', 'PL NO 29610400', 'SET OF METALLIC HOSE', 2, '2026-03-01', '2026-04-15'],
                    ['885', 'DIESEL LOCOMOTIVE WORKS', 'ON MAIL', 'P.L.29230044', 'SET OF METALLIC PIPE', 5, '2026-03-05', '2026-05-01'],
                ],
            )
        ])
        parsed_rows = read_xlsx_rows(xlsx_bytes)
        self.assertEqual(len(parsed_rows), 3)
        self.assertEqual(parsed_rows[1][0], '915')

        client = Client()
        client.force_login(self.user)
        upload_file = SimpleUploadedFile(
            'tracker.xlsx',
            xlsx_bytes,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        resp = client.post(
            reverse('excel_sync:upload'),
            {'tracker_file': upload_file, 'import_mode': 'append'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(SalesOrder.objects.count(), 2)

        self.assertEqual(client.get(reverse('excel_sync:download_excel')).status_code, 200)
        self.assertEqual(client.get(reverse('excel_sync:download_csv')).status_code, 200)
        self.assertEqual(client.get(reverse('excel_sync:download_template')).status_code, 200)

        json_resp = client.get(reverse('excel_sync:backup_json'))
        self.assertEqual(json_resp.status_code, 200)
        payload = json.loads(json_resp.content.decode('utf-8'))
        self.assertEqual(payload['total_orders'], 2)
        self.assertEqual(len(payload['orders']), 2)

    def test_upload_validation_rejects_bad_files_and_rows(self):
        client = Client()
        client.force_login(self.user)
        bad_ext = SimpleUploadedFile('bad.txt', b'hello', content_type='text/plain')
        resp_ext = client.post(
            reverse('excel_sync:upload'),
            {'tracker_file': bad_ext, 'import_mode': 'append'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp_ext.status_code, 400)

        bad_csv = SimpleUploadedFile(
            'bad_qty.csv',
            b'Sales Order No.,Customer Name,Part No.,Description,Order Qty\n101,CUST A,P1,Desc,2.5\n',
            content_type='text/csv',
        )
        resp_qty = client.post(
            reverse('excel_sync:upload'),
            {'tracker_file': bad_csv, 'import_mode': 'append'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp_qty.status_code, 400)
        self.assertEqual(SalesOrder.objects.count(), 0)

        good_csv = SimpleUploadedFile(
            'good.csv',
            b'Sales Order No.,Customer Name,Part No.,Description,Order Qty\n101,CUST A,P1,Desc,2\n',
            content_type='text/csv',
        )
        resp_replace_fail = client.post(
            reverse('excel_sync:upload'),
            {'tracker_file': good_csv, 'import_mode': 'replace', 'action_password': 'wrong'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp_replace_fail.status_code, 403)
