from datetime import date
from django.conf import settings
from django.utils import timezone

STAGE_DEFINITIONS = [
    ('bom', 'BOM'),
    ('clarification', 'Clarification'),
    ('production', 'Production'),
    ('testing', 'Testing/Inspection'),
    ('documentation', 'Documentation'),
    ('dispatch', 'Dispatch'),
]

OVERALL_STATUS_ORDER = [
    'At Risk - Date Passed',
    'Critical - Due Soon',
    'In Progress',
    'Customer Date Missing',
    'Dispatched On Time',
    'Dispatched Late',
]

STAGE_STATUS_ORDER = [
    'Target Pending',
    'In Progress',
    'Completed',
    'Delayed',
]

OVERALL_BADGE_MAP = {
    'At Risk - Date Passed': 'badge-danger',
    'Critical - Due Soon': 'badge-warning',
    'In Progress': 'badge-amber',
    'Customer Date Missing': 'badge-info',
    'Dispatched On Time': 'badge-success',
    'Dispatched Late': 'badge-danger-solid',
}

STAGE_BADGE_MAP = {
    'Target Pending': 'badge-pending',
    'In Progress': 'badge-info',
    'Completed': 'badge-success',
    'Delayed': 'badge-danger',
}


def compute_stage_metrics(
    target_date: date | None,
    actual_date: date | None,
    ref_date: date | None = None,
) -> dict:
    """Compute status, delay days, and display badge for a single process stage."""
    today = ref_date or timezone.localdate()

    if actual_date is not None:
        if target_date is not None and actual_date > target_date:
            delay_days = (actual_date - target_date).days
            status = 'Delayed'
        else:
            delay_days = 0
            status = 'Completed'
        days_remaining = None
    elif target_date is not None:
        if today > target_date:
            delay_days = (today - target_date).days
            status = 'Delayed'
            days_remaining = None
        else:
            delay_days = 0
            status = 'In Progress'
            days_remaining = (target_date - today).days
    else:
        delay_days = 0
        status = 'Target Pending'
        days_remaining = None

    return {
        'target_date': target_date,
        'actual_date': actual_date,
        'status': status,
        'badge_class': STAGE_BADGE_MAP[status],
        'delay_days': delay_days,
        'days_remaining': days_remaining,
    }


def compute_overall_metrics(order, ref_date: date | None = None) -> dict:
    """Compute overall order status, dispatch delay days, and all 6 stage metrics."""
    today = ref_date or timezone.localdate()
    due_soon_days = getattr(settings, 'GFPL_DUE_SOON_DAYS', 7)

    req_date = order.customer_req_dispatch_date
    actual_disp = order.effective_actual_dispatch_date

    if actual_disp is not None:
        if req_date is not None and actual_disp > req_date:
            overall_status = 'Dispatched Late'
            overall_delay_days = (actual_disp - req_date).days
        else:
            overall_status = 'Dispatched On Time'
            overall_delay_days = 0
        is_dispatched = True
        is_delayed_for_customer = overall_status == 'Dispatched Late'
    elif req_date is None:
        overall_status = 'Customer Date Missing'
        overall_delay_days = 0
        is_dispatched = False
        is_delayed_for_customer = False
    else:
        days_until_due = (req_date - today).days
        if days_until_due < 0:
            overall_status = 'At Risk - Date Passed'
            overall_delay_days = abs(days_until_due)
            is_delayed_for_customer = True
        elif days_until_due <= due_soon_days:
            overall_status = 'Critical - Due Soon'
            overall_delay_days = 0
            is_delayed_for_customer = False
        else:
            overall_status = 'In Progress'
            overall_delay_days = 0
            is_delayed_for_customer = False
        is_dispatched = False

    stages = {}
    stage_list = []
    stage_statuses = set()
    total_stage_delay = 0

    for key, label in STAGE_DEFINITIONS:
        target = getattr(order, f'{key}_target_date')
        actual = getattr(order, f'{key}_actual_date')
        if key == 'dispatch' and actual is None and order.actual_dispatch_date is not None:
            actual = order.actual_dispatch_date
        metrics = compute_stage_metrics(target, actual, today)
        metrics['key'] = key
        metrics['label'] = label
        stages[key] = metrics
        stage_list.append(metrics)
        stage_statuses.add(metrics['status'])
        total_stage_delay += metrics['delay_days']

    return {
        'overall_status': overall_status,
        'overall_badge_class': OVERALL_BADGE_MAP[overall_status],
        'overall_delay_days': overall_delay_days,
        'is_dispatched': is_dispatched,
        'is_delayed_for_customer': is_delayed_for_customer,
        'effective_actual_dispatch_date': actual_disp,
        'stages': stages,
        'stage_list': stage_list,
        'stage_statuses': stage_statuses,
        'total_stage_delay': total_stage_delay,
    }


def order_to_dict(order, ref_date: date | None = None) -> dict:
    """Convert a SalesOrder and its computed metrics into a plain dictionary."""
    metrics = compute_overall_metrics(order, ref_date)

    rm_items_data = []
    for item in order.rm_items.all():
        rm_metrics = item.compute_status(ref_date)
        rm_items_data.append({
            'id': item.id,
            'item_name': item.item_name,
            'specification': item.specification,
            'quantity': str(item.quantity),
            'unit': item.unit,
            'supplier_name': item.supplier_name,
            'required_date': item.required_date.isoformat() if item.required_date else None,
            'received_date': item.received_date.isoformat() if item.received_date else None,
            'remarks': item.remarks,
            'status': rm_metrics['status'],
            'delay_days': rm_metrics['delay_days'],
        })

    stage_dates = {}
    for key, _label in STAGE_DEFINITIONS:
        st = metrics['stages'][key]
        stage_dates[key] = {
            'target_date': st['target_date'].isoformat() if st['target_date'] else None,
            'actual_date': st['actual_date'].isoformat() if st['actual_date'] else None,
            'status': st['status'],
            'delay_days': st['delay_days'],
        }

    return {
        'id': order.id,
        'sales_order_no': order.sales_order_no,
        'customer_name': order.customer_name,
        'customer_po_ref': order.customer_po_ref,
        'part_no': order.part_no,
        'description': order.description,
        'order_qty': order.order_qty,
        'order_date': order.order_date.isoformat() if order.order_date else None,
        'customer_req_dispatch_date': (
            order.customer_req_dispatch_date.isoformat()
            if order.customer_req_dispatch_date
            else None
        ),
        'actual_dispatch_date': (
            metrics['effective_actual_dispatch_date'].isoformat()
            if metrics['effective_actual_dispatch_date']
            else None
        ),
        'overall_status': metrics['overall_status'],
        'overall_delay_days': metrics['overall_delay_days'],
        'stages': stage_dates,
        'remarks': order.remarks,
        'rm_items': rm_items_data,
        'created_at': order.created_at.isoformat() if order.created_at else None,
        'updated_at': order.updated_at.isoformat() if order.updated_at else None,
    }
