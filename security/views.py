from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from .forms import ActionPasswordVerifyForm, ChangePasswordForm
from .services import change_action_password


@login_required
@require_POST
def change_password_view(request):
    """Handle changing the protected-action password via form or fetch/AJAX."""
    form = ChangePasswordForm(request.POST)
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    if form.is_valid():
        ok, msg = change_action_password(
            form.cleaned_data['current_password'],
            form.cleaned_data['new_password'],
        )
        if ok:
            if is_ajax:
                return JsonResponse({'ok': True, 'message': msg})
            messages.success(request, msg)
            return redirect('dashboard:index')
        if is_ajax:
            return JsonResponse({'ok': False, 'errors': {'__all__': [msg]}}, status=400)
        messages.error(request, msg)
        return redirect('dashboard:index')

    if is_ajax:
        return JsonResponse({'ok': False, 'errors': form.errors}, status=400)

    for field, errs in form.errors.items():
        for err in errs:
            messages.error(request, f'{field}: {err}' if field != '__all__' else err)
    return redirect('dashboard:index')


@login_required
@require_POST
def verify_password_view(request):
    """Verify the protected-action password before revealing/submitting sensitive actions."""
    form = ActionPasswordVerifyForm(request.POST)
    if form.is_valid():
        return JsonResponse({'ok': True, 'message': 'Password verified.'})
    return JsonResponse({'ok': False, 'errors': form.errors}, status=403)
