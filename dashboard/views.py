from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render
from django.views.decorators.http import require_GET

from orders.forms import SalesOrderForm
from rm_monitoring.forms import RMItemForm
from security.forms import ChangePasswordForm
from .analytics import build_analytics_charts_context, build_dashboard_context


@login_required
@require_GET
def index_view(request):
    """Option 1 (Overall): GFPL Sales Order End-to-End Monitoring page."""
    search_query = request.GET.get('q', '').strip()
    overall_filter = request.GET.get('overall_status', '').strip()
    stage_filter = request.GET.get('stage_status', '').strip()
    per_page_raw = request.GET.get('per_page', '50').strip()

    ctx = build_dashboard_context(
        search_query=search_query,
        overall_filter=overall_filter,
        stage_filter=stage_filter,
    )

    filtered_orders = ctx['filtered_orders']
    if per_page_raw == 'all':
        page_obj = None
        display_orders = filtered_orders
        per_page = 'all'
    else:
        try:
            per_page_int = max(10, min(250, int(per_page_raw)))
        except ValueError:
            per_page_int = 50
        paginator = Paginator(filtered_orders, per_page_int)
        page_number = request.GET.get('page', 1)
        page_obj = paginator.get_page(page_number)
        display_orders = list(page_obj.object_list)
        per_page = str(per_page_int)

    ctx.update({
        'display_orders': display_orders,
        'page_obj': page_obj,
        'per_page': per_page,
        'search_query': search_query,
        'overall_filter': overall_filter,
        'stage_filter': stage_filter,
        'order_form': SalesOrderForm(),
        'rm_form': RMItemForm(),
        'change_password_form': ChangePasswordForm(),
        'active_nav': 'overall',
    })
    return render(request, 'dashboard/index.html', ctx)


@login_required
@require_GET
def analytics_dashboard_view(request):
    """Option 2 (Dashboard): Comprehensive analytics with interactive graphs and charts."""
    ctx = build_analytics_charts_context()
    ctx['active_nav'] = 'dashboard'
    return render(request, 'dashboard/analytics.html', ctx)
