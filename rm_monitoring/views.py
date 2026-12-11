from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_GET, require_POST

from orders.models import SalesOrder
from security.forms import ActionPasswordVerifyForm
from .forms import RMItemForm
from .models import RMItem


@login_required
@require_GET
def list_rm_items_view(request, order_id: int):
    """Return all RM items for a given Sales Order as JSON."""
    order = get_object_or_404(SalesOrder, pk=order_id)
    items = []
    for item in order.rm_items.all():
        st = item.compute_status()
        items.append({
            'id': item.id,
            'item_name': item.item_name,
            'specification': item.specification,
            'quantity': str(item.quantity),
            'unit': item.unit,
            'supplier_name': item.supplier_name,
            'required_date': item.required_date.isoformat() if item.required_date else None,
            'received_date': item.received_date.isoformat() if item.received_date else None,
            'remarks': item.remarks,
            'status': st['status'],
            'delay_days': st['delay_days'],
            'badge_class': st['badge_class'],
        })
    return JsonResponse({
        'ok': True,
        'sales_order_no': order.sales_order_no,
        'customer_name': order.customer_name,
        'items': items,
    })


@login_required
@require_POST
def add_rm_item_view(request, order_id: int):
    """Add an RM / Consumable item to a Sales Order."""
    order = get_object_or_404(SalesOrder, pk=order_id)
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    form = RMItemForm(request.POST)

    if form.is_valid():
        item = form.save(commit=False)
        item.sales_order = order
        item.save()
        if is_ajax:
            st = item.compute_status()
            return JsonResponse({
                'ok': True,
                'message': f'RM item "{item.item_name}" added.',
                'item': {
                    'id': item.id,
                    'item_name': item.item_name,
                    'status': st['status'],
                },
            })
        messages.success(request, f'RM item "{item.item_name}" added.')
        return redirect('orders:detail', pk=order.id)

    if is_ajax:
        return JsonResponse({'ok': False, 'errors': form.errors}, status=400)
    messages.error(request, 'Please fix errors in the RM item form.')
    return redirect('orders:detail', pk=order.id)


@login_required
@require_POST
def update_rm_item_view(request, item_id: int):
    """Update an RM item (requires Edit/Delete password)."""
    item = get_object_or_404(RMItem, pk=item_id)
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    pwd_form = ActionPasswordVerifyForm(request.POST)
    if not pwd_form.is_valid():
        if is_ajax:
            return JsonResponse({'ok': False, 'errors': pwd_form.errors}, status=403)
        messages.error(request, 'Incorrect Edit/Delete password.')
        return redirect('orders:detail', pk=item.sales_order_id)

    form = RMItemForm(request.POST, instance=item)
    if form.is_valid():
        updated = form.save()
        if is_ajax:
            return JsonResponse({'ok': True, 'message': f'RM item "{updated.item_name}" updated.'})
        messages.success(request, f'RM item "{updated.item_name}" updated.')
        return redirect('orders:detail', pk=item.sales_order_id)

    if is_ajax:
        return JsonResponse({'ok': False, 'errors': form.errors}, status=400)
    messages.error(request, 'Invalid RM item data.')
    return redirect('orders:detail', pk=item.sales_order_id)


@login_required
@require_POST
def delete_rm_item_view(request, item_id: int):
    """Delete an RM item (requires Edit/Delete password)."""
    item = get_object_or_404(RMItem, pk=item_id)
    order_id = item.sales_order_id
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    pwd_form = ActionPasswordVerifyForm(request.POST)
    if not pwd_form.is_valid():
        if is_ajax:
            return JsonResponse({'ok': False, 'errors': pwd_form.errors}, status=403)
        messages.error(request, 'Incorrect Edit/Delete password.')
        return redirect('orders:detail', pk=order_id)

    name = item.item_name
    item.delete()
    if is_ajax:
        return JsonResponse({'ok': True, 'message': f'RM item "{name}" deleted.'})
    messages.success(request, f'RM item "{name}" deleted.')
    return redirect('orders:detail', pk=order_id)
