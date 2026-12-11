import csv
import io
import json
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from dashboard.analytics import build_dashboard_context
from orders.calculations import STAGE_DEFINITIONS, compute_overall_metrics, order_to_dict
from orders.models import SalesOrder
from security.services import verify_action_password
from .validators import parse_tracker_file
from .xlsx_utils import build_xlsx_workbook

EXPORT_HEADERS = [
    'Sr. No.',
    'Sales Order No.',
    'Customer Name',
    'Customer PO/Ref.',
    'Part No.',
    'Description',
    'Order Qty',
    'Order Date',
    'Customer Req. Dispatch Date',
    'Actual Dispatch Date',
    'Overall Status',
    'Overall Delay Days',
    'BOM Target', 'BOM Actual', 'BOM Status', 'BOM Delay Days',
    'Clarification Target', 'Clarification Actual', 'Clarification Status', 'Clarification Delay Days',
    'Production Target', 'Production Actual', 'Production Status', 'Production Delay Days',
    'Testing/Inspection Target', 'Testing/Inspection Actual', 'Testing Status', 'Testing Delay Days',
    'Documentation Target', 'Documentation Actual', 'Documentation Status', 'Documentation Delay Days',
    'Dispatch Target', 'Dispatch Actual', 'Dispatch Status', 'Dispatch Delay Days',
    'Remarks',
]

TEMPLATE_HEADERS = [
    'Sales Order No.',
    'Customer Name',
    'Customer PO/Ref.',
    'Part No.',
    'Description',
    'Order Qty',
    'Order Date',
    'Customer Required Dispatch Date',
    'Actual Dispatch Date',
    'BOM Target', 'BOM Actual',
    'Clarification Target', 'Clarification Actual',
    'Production Target', 'Production Actual',
    'Testing/Inspection Target', 'Testing/Inspection Actual',
    'Documentation Target', 'Documentation Actual',
    'Dispatch Target', 'Dispatch Actual',
    'Remarks',
]


def _fmt_date(d) -> str:
    return d.isoformat() if d else ''


def _build_export_rows(orders: list[SalesOrder]) -> list[list]:
    today = timezone.localdate()
    rows = []
    for idx, order in enumerate(orders, start=1):
        m = compute_overall_metrics(order, ref_date=today)
        row = [
            idx,
            order.sales_order_no,
            order.customer_name,
            order.customer_po_ref,
            order.part_no,
            order.description,
            order.order_qty,
            _fmt_date(order.order_date),
            _fmt_date(order.customer_req_dispatch_date),
            _fmt_date(m['effective_actual_dispatch_date']),
            m['overall_status'],
            m['overall_delay_days'],
        ]
        for key, _label in STAGE_DEFINITIONS:
            st = m['stages'][key]
            row.extend([
                _fmt_date(st['target_date']),
                _fmt_date(st['actual_date']),
                st['status'],
                st['delay_days'],
            ])
        row.append(order.remarks)
        rows.append(row)
    return rows


@login_required
@require_POST
def upload_tracker_view(request):
    """Upload and validate an Excel (.xlsx) or CSV Sales Order tracker."""
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    uploaded = request.FILES.get('tracker_file')
    import_mode = request.POST.get('import_mode', 'append').strip().lower()

    if not uploaded:
        msg = 'Please select an .xlsx or .csv file to upload.'
        if is_ajax:
            return JsonResponse({'ok': False, 'errors': [msg]}, status=400)
        messages.error(request, msg)
        return redirect('dashboard:index')

    if import_mode == 'replace':
        pwd = request.POST.get('action_password', '')
        if not verify_action_password(pwd):
            msg = 'Valid Edit/Delete password is required to replace existing data.'
            if is_ajax:
                return JsonResponse({'ok': False, 'errors': [msg]}, status=403)
            messages.error(request, msg)
            return redirect('dashboard:index')

    valid_forms, errors = parse_tracker_file(uploaded)
    if errors and not valid_forms:
        if is_ajax:
            return JsonResponse({'ok': False, 'errors': errors[:15]}, status=400)
        for err in errors[:5]:
            messages.error(request, err)
        return redirect('dashboard:index')

    if errors:
        # Strict validation: abort batch if any row has invalid data so user can review cleanly
        if is_ajax:
            return JsonResponse({
                'ok': False,
                'errors': errors[:15],
                'message': f'Validation failed on {len(errors)} row(s). No records were imported.',
            }, status=400)
        messages.error(request, f'Validation failed on {len(errors)} row(s): {errors[0]}')
        return redirect('dashboard:index')

    with transaction.atomic():
        if import_mode == 'replace':
            SalesOrder.objects.all().delete()
        for form in valid_forms:
            form.save()

    msg = f'Successfully imported {len(valid_forms)} sales order(s) from "{uploaded.name}".'
    if is_ajax:
        return JsonResponse({'ok': True, 'message': msg, 'imported_count': len(valid_forms)})
    messages.success(request, msg)
    return redirect('dashboard:index')


@login_required
@require_GET
def download_excel_view(request):
    """Download formatted Excel (.xlsx) Sales Order Monitoring report."""
    orders = list(SalesOrder.objects.order_by('-id'))
    detail_rows = _build_export_rows(orders)

    ctx = build_dashboard_context()
    kpi = ctx['kpis']
    summary_headers = ['Metric', 'Value']
    summary_rows = [
        ['Total Sales Orders', kpi['total_orders']],
        ['In Progress', kpi['in_progress']],
        ['Critical - Due Soon', kpi['critical_due_soon']],
        ['At Risk - Date Passed', kpi['at_risk']],
        ['Dispatched On Time', kpi['dispatched_on_time']],
        ['Dispatched Late', kpi['dispatched_late']],
        ['Total Dispatched', kpi['total_dispatched']],
        ['RM Items Entered', ctx['rm_summary']['entered']],
        ['RM Items Overdue', ctx['rm_summary']['overdue']],
    ]

    cust_headers = ['Sr. No.', 'Customer Name', 'Total Orders', 'Pending', 'Delayed', 'On Time', 'Delay %']
    cust_rows = [
        [
            c['sr_no'], c['customer_name'], c['total_orders'],
            c['pending_orders'], c['delayed_orders'], c['on_time_orders'],
            f"{c['delay_pct']}%",
        ]
        for c in ctx['customer_rows']
    ]

    xlsx_bytes = build_xlsx_workbook([
        ('Sales Order Monitoring', EXPORT_HEADERS, detail_rows),
        ('KPI Summary', summary_headers, summary_rows),
        ('Customer Delay Status', cust_headers, cust_rows),
    ])

    stamp = timezone.localdate().isoformat()
    response = HttpResponse(
        xlsx_bytes,
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = f'attachment; filename="GFPL_Sales_Order_Report_{stamp}.xlsx"'
    return response


@login_required
@require_GET
def download_template_view(request):
    """Download a sample Excel (.xlsx) tracker template with expected headers."""
    sample_row = [
        '915',
        'CHITTRANJAN RAILWAY',
        '3231355103072',
        'PL NO 29610400',
        'SET OF METALLIC HOSE (EACH SET CONSIST OF 2 ITEMS)',
        2,
        '2026-03-01',
        '2026-04-15',
        '',
        '2026-03-05', '2026-03-04',
        '2026-03-08', '',
        '2026-03-25', '',
        '2026-04-02', '',
        '2026-04-08', '',
        '2026-04-15', '',
        'Sample row - replace with your tracker data',
    ]
    xlsx_bytes = build_xlsx_workbook([
        ('Tracker Template', TEMPLATE_HEADERS, [sample_row]),
    ])
    response = HttpResponse(
        xlsx_bytes,
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = 'attachment; filename="GFPL_Sales_Order_Template.xlsx"'
    return response


@login_required
@require_GET
def download_csv_view(request):
    """Download UTF-8 BOM CSV export of all Sales Orders and computed delays."""
    orders = list(SalesOrder.objects.order_by('-id'))
    rows = _build_export_rows(orders)

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(EXPORT_HEADERS)
    writer.writerows(rows)

    stamp = timezone.localdate().isoformat()
    response = HttpResponse(
        '\ufeff' + buf.getvalue(),
        content_type='text/csv; charset=utf-8',
    )
    response['Content-Disposition'] = f'attachment; filename="GFPL_Sales_Orders_{stamp}.csv"'
    return response


@login_required
@require_GET
def backup_json_view(request):
    """Download full JSON backup of Sales Orders and RM items (no DRF serializers)."""
    today = timezone.localdate()
    orders = SalesOrder.objects.prefetch_related('rm_items').order_by('-id')
    payload = {
        'exported_at': timezone.now().isoformat(),
        'system': 'GFPL Sales Order End-to-End Monitoring',
        'total_orders': orders.count(),
        'orders': [order_to_dict(o, ref_date=today) for o in orders],
    }

    stamp = today.isoformat()
    response = HttpResponse(
        json.dumps(payload, indent=2, cls=DjangoJSONEncoder),
        content_type='application/json; charset=utf-8',
    )
    response['Content-Disposition'] = f'attachment; filename="GFPL_Sales_Order_Backup_{stamp}.json"'
    return response
