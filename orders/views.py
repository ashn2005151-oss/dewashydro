from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from security.forms import ActionPasswordVerifyForm
from .calculations import order_to_dict
from .forms import SalesOrderForm
from .models import SalesOrder


@login_required
@require_POST
def create_order_view(request):
    """Create a new Sales Order (no password required)."""
    form = SalesOrderForm(request.POST)
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    if form.is_valid():
        order = form.save()
        if is_ajax:
            return JsonResponse({
                'ok': True,
                'message': f'Sales Order {order.sales_order_no} added successfully.',
                'order': order_to_dict(order),
            })
        messages.success(request, f'Sales Order {order.sales_order_no} added successfully.')
        return redirect('dashboard:index')

    if is_ajax:
        return JsonResponse({'ok': False, 'errors': form.errors}, status=400)

    messages.error(request, 'Please correct the errors in the Sales Order form.')
    return redirect('dashboard:index')


@login_required
@require_GET
def order_detail_view(request, pk: int):
    """Return Sales Order details (JSON for modal editing or HTML detail page)."""
    order = get_object_or_404(SalesOrder.objects.prefetch_related('rm_items'), pk=pk)
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.GET.get('format') == 'json':
        return JsonResponse({'ok': True, 'order': order_to_dict(order)})

    from rm_monitoring.forms import RMItemForm

    return render(
        request,
        'orders/detail.html',
        {
            'order': order,
            'order_data': order_to_dict(order),
            'rm_form': RMItemForm(),
            'active_nav': 'overall',
        },
    )


@login_required
@require_POST
def edit_order_view(request, pk: int):
    """Edit an existing Sales Order after verifying the Edit/Delete password."""
    order = get_object_or_404(SalesOrder, pk=pk)
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    pwd_form = ActionPasswordVerifyForm(request.POST)
    if not pwd_form.is_valid():
        if is_ajax:
            return JsonResponse({'ok': False, 'errors': pwd_form.errors}, status=403)
        messages.error(request, 'Incorrect Edit/Delete password.')
        return redirect('dashboard:index')

    form = SalesOrderForm(request.POST, instance=order)
    if form.is_valid():
        updated = form.save()
        if is_ajax:
            return JsonResponse({
                'ok': True,
                'message': f'Sales Order {updated.sales_order_no} updated successfully.',
                'order': order_to_dict(updated),
            })
        messages.success(request, f'Sales Order {updated.sales_order_no} updated successfully.')
        return redirect('dashboard:index')

    if is_ajax:
        return JsonResponse({'ok': False, 'errors': form.errors}, status=400)
    messages.error(request, 'Please fix validation errors before saving.')
    return redirect('dashboard:index')


@login_required
@require_POST
def delete_order_view(request, pk: int):
    """Delete a Sales Order after verifying the Edit/Delete password."""
    order = get_object_or_404(SalesOrder, pk=pk)
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    pwd_form = ActionPasswordVerifyForm(request.POST)
    if not pwd_form.is_valid():
        if is_ajax:
            return JsonResponse({'ok': False, 'errors': pwd_form.errors}, status=403)
        messages.error(request, 'Incorrect Edit/Delete password.')
        return redirect('dashboard:index')

    so_no = order.sales_order_no
    order.delete()
    if is_ajax:
        return JsonResponse({'ok': True, 'message': f'Sales Order {so_no} deleted.'})
    messages.success(request, f'Sales Order {so_no} deleted.')
    return redirect('dashboard:index')


@login_required
@require_POST
def clear_all_orders_view(request):
    """Delete all Sales Orders and RM items after verifying password."""
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    pwd_form = ActionPasswordVerifyForm(request.POST)

    if not pwd_form.is_valid():
        if is_ajax:
            return JsonResponse({'ok': False, 'errors': pwd_form.errors}, status=403)
        messages.error(request, 'Incorrect password. Clear All Data aborted.')
        return redirect('dashboard:index')

    with transaction.atomic():
        count = SalesOrder.objects.count()
        SalesOrder.objects.all().delete()

    msg = f'Cleared all {count} sales orders from the database.'
    if is_ajax:
        return JsonResponse({'ok': True, 'message': msg})
    messages.success(request, msg)
    return redirect('dashboard:index')
