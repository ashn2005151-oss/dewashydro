from collections import defaultdict
from django.utils import timezone

from orders.calculations import (
    OVERALL_BADGE_MAP,
    OVERALL_STATUS_ORDER,
    STAGE_BADGE_MAP,
    STAGE_DEFINITIONS,
    STAGE_STATUS_ORDER,
    compute_overall_metrics,
)
from orders.models import SalesOrder
from rm_monitoring.models import RMItem


def build_dashboard_context(
    search_query: str = '',
    overall_filter: str = '',
    stage_filter: str = '',
) -> dict:
    """Compute all KPIs, dashboards, customer-wise delays, and filtered order rows."""
    today = timezone.localdate()
    orders = list(SalesOrder.objects.prefetch_related('rm_items').order_by('-id'))
    total_orders = len(orders)

    overall_counts = {status: 0 for status in OVERALL_STATUS_ORDER}
    stage_counts = {
        key: {st: 0 for st in STAGE_STATUS_ORDER}
        for key, _label in STAGE_DEFINITIONS
    }
    customer_stats = defaultdict(
        lambda: {
            'customer_name': '',
            'total_orders': 0,
            'pending_orders': 0,
            'delayed_orders': 0,
            'on_time_orders': 0,
        }
    )

    enriched_orders = []
    q_lower = search_query.strip().lower()

    for order in orders:
        metrics = compute_overall_metrics(order, ref_date=today)
        status = metrics['overall_status']
        overall_counts[status] = overall_counts.get(status, 0) + 1

        for key, _label in STAGE_DEFINITIONS:
            st_status = metrics['stages'][key]['status']
            stage_counts[key][st_status] = stage_counts[key].get(st_status, 0) + 1

        cust_key = order.customer_name.strip().upper()
        c_stat = customer_stats[cust_key]
        if not c_stat['customer_name']:
            c_stat['customer_name'] = order.customer_name.strip()
        c_stat['total_orders'] += 1
        if not metrics['is_dispatched']:
            c_stat['pending_orders'] += 1
        if metrics['is_delayed_for_customer']:
            c_stat['delayed_orders'] += 1
        elif metrics['is_dispatched']:
            c_stat['on_time_orders'] += 1

        rm_list = list(order.rm_items.all())
        rm_overdue_count = sum(
            1 for r in rm_list if r.compute_status(today)['status'] == 'Overdue'
        )

        row = {
            'order': order,
            'metrics': metrics,
            'rm_count': len(rm_list),
            'rm_overdue_count': rm_overdue_count,
        }

        # Apply search & dropdown filters
        if q_lower:
            haystack = ' '.join([
                order.sales_order_no or '',
                order.customer_name or '',
                order.customer_po_ref or '',
                order.part_no or '',
                order.description or '',
            ]).lower()
            if q_lower not in haystack:
                continue

        if overall_filter and status != overall_filter:
            continue

        if stage_filter and stage_filter not in metrics['stage_statuses']:
            continue

        enriched_orders.append(row)

    # KPI Summary
    dispatched_on_time = overall_counts.get('Dispatched On Time', 0)
    dispatched_late = overall_counts.get('Dispatched Late', 0)
    kpis = {
        'total_orders': total_orders,
        'in_progress': overall_counts.get('In Progress', 0),
        'critical_due_soon': overall_counts.get('Critical - Due Soon', 0),
        'at_risk': overall_counts.get('At Risk - Date Passed', 0),
        'dispatched_on_time': dispatched_on_time,
        'dispatched_late': dispatched_late,
        'total_dispatched': dispatched_on_time + dispatched_late,
    }

    # Overall Status Dashboard breakdown
    overall_dashboard = []
    for st in OVERALL_STATUS_ORDER:
        cnt = overall_counts.get(st, 0)
        if cnt > 0 or total_orders == 0:
            pct = round((cnt / total_orders) * 100) if total_orders else 0
            overall_dashboard.append({
                'label': st,
                'count': cnt,
                'percent': pct,
                'badge_class': OVERALL_BADGE_MAP[st],
            })

    # Process / Stage Status Dashboard
    stage_dashboard = []
    for key, label in STAGE_DEFINITIONS:
        items = []
        for st in STAGE_STATUS_ORDER:
            cnt = stage_counts[key][st]
            if cnt > 0 or total_orders == 0:
                items.append({
                    'status': st,
                    'count': cnt,
                    'badge_class': STAGE_BADGE_MAP[st],
                })
        stage_dashboard.append({
            'key': key,
            'label': label,
            'items': items,
        })

    # RM / Consumable Monitoring
    rm_items = list(RMItem.objects.all())
    rm_received = 0
    rm_overdue = 0
    rm_pending = 0
    for item in rm_items:
        st = item.compute_status(today)['status']
        if st == 'Received':
            rm_received += 1
        elif st == 'Overdue':
            rm_overdue += 1
        else:
            rm_pending += 1

    rm_summary = {
        'entered': len(rm_items),
        'overdue': rm_overdue,
        'received': rm_received,
        'pending': rm_pending,
    }

    # Customer-wise Delay Order Status
    customer_rows = []
    sorted_customers = sorted(
        customer_stats.values(),
        key=lambda c: (-c['delayed_orders'], -c['total_orders'], c['customer_name'].lower()),
    )
    for idx, c in enumerate(sorted_customers, start=1):
        delay_pct = (
            round((c['delayed_orders'] / c['total_orders']) * 100)
            if c['total_orders']
            else 0
        )
        customer_rows.append({
            'sr_no': idx,
            'customer_name': c['customer_name'],
            'total_orders': c['total_orders'],
            'pending_orders': c['pending_orders'],
            'delayed_orders': c['delayed_orders'],
            'on_time_orders': c['on_time_orders'],
            'delay_pct': delay_pct,
        })

    return {
        'kpis': kpis,
        'overall_dashboard': overall_dashboard,
        'stage_dashboard': stage_dashboard,
        'rm_summary': rm_summary,
        'customer_rows': customer_rows,
        'filtered_orders': enriched_orders,
        'filtered_count': len(enriched_orders),
        'total_count': total_orders,
        'overall_status_choices': OVERALL_STATUS_ORDER,
        'stage_status_choices': STAGE_STATUS_ORDER,
        'stage_definitions': STAGE_DEFINITIONS,
    }


def build_analytics_charts_context() -> dict:
    """Build aggregated datasets for the visual Dashboard charts & insights page."""
    today = timezone.localdate()
    base = build_dashboard_context()
    orders = list(SalesOrder.objects.prefetch_related('rm_items').order_by('-id'))

    total_qty = sum(o.order_qty for o in orders)
    delayed_days_list = []
    stage_delay_totals = {key: 0 for key, _label in STAGE_DEFINITIONS}
    stage_delay_counts = {key: 0 for key, _label in STAGE_DEFINITIONS}
    monthly_orders = defaultdict(int)
    monthly_dispatched = defaultdict(int)
    urgent_orders = []

    for row in base['filtered_orders']:
        order = row['order']
        m = row['metrics']
        if m['overall_delay_days'] > 0:
            delayed_days_list.append(m['overall_delay_days'])

        if order.order_date:
            monthly_orders[order.order_date.strftime('%Y-%m')] += 1
        disp_dt = m['effective_actual_dispatch_date']
        if disp_dt:
            monthly_dispatched[disp_dt.strftime('%Y-%m')] += 1

        for key, _label in STAGE_DEFINITIONS:
            st = m['stages'][key]
            if st['delay_days'] > 0:
                stage_delay_totals[key] += st['delay_days']
                stage_delay_counts[key] += 1

        if m['overall_status'] in ('At Risk - Date Passed', 'Critical - Due Soon'):
            urgent_orders.append({
                'id': order.id,
                'sales_order_no': order.sales_order_no,
                'customer_name': order.customer_name,
                'part_no': order.part_no,
                'req_date': order.customer_req_dispatch_date,
                'overall_status': m['overall_status'],
                'badge_class': m['overall_badge_class'],
                'delay_days': m['overall_delay_days'],
            })

    urgent_orders.sort(key=lambda x: (-x['delay_days'], x['req_date'] or today))

    total_dispatched = base['kpis']['total_dispatched']
    on_time_rate = (
        round((base['kpis']['dispatched_on_time'] / total_dispatched) * 100)
        if total_dispatched
        else 0
    )
    avg_delay_days = (
        round(sum(delayed_days_list) / len(delayed_days_list), 1)
        if delayed_days_list
        else 0.0
    )

    overall_color_map = {
        'At Risk - Date Passed': '#dc2626',
        'Critical - Due Soon': '#ea580c',
        'In Progress': '#d97706',
        'Customer Date Missing': '#2563eb',
        'Dispatched On Time': '#16a34a',
        'Dispatched Late': '#991b1b',
    }
    overall_chart_data = [
        {
            'label': item['label'],
            'value': item['count'],
            'percent': item['percent'],
            'color': overall_color_map.get(item['label'], '#64748b'),
        }
        for item in base['overall_dashboard']
    ]

    stage_chart_data = []
    for stage in base['stage_dashboard']:
        status_map = {it['status']: it['count'] for it in stage['items']}
        stage_chart_data.append({
            'label': stage['label'],
            'completed': status_map.get('Completed', 0),
            'in_progress': status_map.get('In Progress', 0),
            'pending': status_map.get('Target Pending', 0),
            'delayed': status_map.get('Delayed', 0),
        })

    stage_bottleneck_data = [
        {
            'label': label,
            'delay_days': stage_delay_totals[key],
            'delayed_orders': stage_delay_counts[key],
        }
        for key, label in STAGE_DEFINITIONS
    ]

    top_customers_data = [
        {
            'label': c['customer_name'],
            'delayed': c['delayed_orders'],
            'on_time_or_active': max(0, c['total_orders'] - c['delayed_orders']),
            'total': c['total_orders'],
            'delay_pct': c['delay_pct'],
        }
        for c in base['customer_rows'][:8]
    ]

    all_months = sorted(set(monthly_orders.keys()) | set(monthly_dispatched.keys()))[-10:]
    monthly_trend_data = [
        {
            'label': ym,
            'received': monthly_orders.get(ym, 0),
            'dispatched': monthly_dispatched.get(ym, 0),
        }
        for ym in all_months
    ]

    rm_summary = base['rm_summary']
    rm_chart_data = [
        {'label': 'Received', 'value': rm_summary['received'], 'color': '#2563eb'},
        {'label': 'Pending', 'value': rm_summary['pending'], 'color': '#d97706'},
        {'label': 'Overdue', 'value': rm_summary['overdue'], 'color': '#dc2626'},
    ]

    overdue_rm_items = []
    for item in RMItem.objects.select_related('sales_order').all():
        st = item.compute_status(today)
        if st['status'] == 'Overdue':
            overdue_rm_items.append({
                'order_id': item.sales_order_id,
                'sales_order_no': item.sales_order.sales_order_no,
                'customer_name': item.sales_order.customer_name,
                'item_name': item.item_name,
                'quantity': item.quantity,
                'unit': item.unit,
                'required_date': item.required_date,
                'delay_days': st['delay_days'],
            })
    overdue_rm_items.sort(key=lambda x: -x['delay_days'])

    charts_payload = {
        'overall': overall_chart_data,
        'stages': stage_chart_data,
        'bottlenecks': stage_bottleneck_data,
        'customers': top_customers_data,
        'monthly': monthly_trend_data,
        'rm': rm_chart_data,
    }

    return {
        'kpis': base['kpis'],
        'total_qty': total_qty,
        'on_time_rate': on_time_rate,
        'avg_delay_days': avg_delay_days,
        'rm_summary': rm_summary,
        'urgent_orders': urgent_orders[:12],
        'overdue_rm_items': overdue_rm_items[:12],
        'charts_payload': charts_payload,
    }
