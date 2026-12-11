from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import AccountPasswordChangeForm, LoginForm, ProfileUpdateForm, RegisterForm
from .models import LoginActivity, UserProfile
from .services import ensure_default_operator_exists, get_or_create_profile, record_auth_event

User = get_user_model()


def login_view(request):
    """Sign in page for GFPL Sales Order Monitoring."""
    if request.user.is_authenticated:
        return redirect('dashboard:overall')

    seeded = ensure_default_operator_exists()
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user is not None and user.is_active:
                login(request, user)
                record_auth_event(request, user, LoginActivity.EVENT_LOGIN)
                messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
                next_url = request.POST.get('next') or request.GET.get('next') or ''
                if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                    return redirect(next_url)
                return redirect('dashboard:overall')
            form.add_error(None, 'Invalid username or password.')
    else:
        form = LoginForm()

    return render(
        request,
        'accounts/login.html',
        {
            'form': form,
            'next': request.GET.get('next', ''),
            'default_seeded': seeded or (User.objects.count() == 1 and User.objects.filter(username='gfpl_admin').exists()),
        },
    )


def register_view(request):
    """Create a new GFPL operator account."""
    if request.user.is_authenticated:
        return redirect('dashboard:overall')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
                first_name=form.cleaned_data['first_name'],
                last_name=form.cleaned_data.get('last_name', ''),
            )
            UserProfile.objects.create(
                user=user,
                department=form.cleaned_data.get('department') or 'Operations',
                designation=form.cleaned_data.get('designation') or 'Monitoring Coordinator',
                phone=form.cleaned_data.get('phone') or '',
            )
            login(request, user)
            record_auth_event(request, user, LoginActivity.EVENT_LOGIN)
            messages.success(request, f'Account "{user.username}" created and signed in.')
            return redirect('dashboard:overall')
    else:
        form = RegisterForm()

    return render(request, 'accounts/register.html', {'form': form})


@login_required
@require_POST
def logout_view(request):
    """Log out the current user and record last logout timestamp."""
    user = request.user
    record_auth_event(request, user, LoginActivity.EVENT_LOGOUT)
    logout(request)
    messages.info(request, 'You have been logged out safely.')
    return redirect('accounts:login')


@login_required
def profile_view(request):
    """Profile management page showing user details, last login/logout, and activity log."""
    profile = get_or_create_profile(request.user)
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, user=request.user)
        if form.is_valid():
            u = request.user
            u.first_name = form.cleaned_data['first_name']
            u.last_name = form.cleaned_data.get('last_name', '')
            u.email = form.cleaned_data['email']
            u.save(update_fields=['first_name', 'last_name', 'email'])

            if profile is not None:
                profile.department = (form.cleaned_data.get('department') or '').strip()
                profile.designation = (form.cleaned_data.get('designation') or '').strip()
                profile.phone = (form.cleaned_data.get('phone') or '').strip()
                profile.save(update_fields=['department', 'designation', 'phone', 'updated_at'])

            msg = 'Profile details updated successfully.'
            if is_ajax:
                return JsonResponse({'ok': True, 'message': msg})
            messages.success(request, msg)
            return redirect('accounts:profile')

        if is_ajax:
            return JsonResponse({'ok': False, 'errors': form.errors}, status=400)
        messages.error(request, 'Please fix the highlighted profile fields.')
    else:
        form = ProfileUpdateForm(
            user=request.user,
            initial={
                'first_name': request.user.first_name,
                'last_name': request.user.last_name,
                'email': request.user.email,
                'department': profile.department if profile else '',
                'designation': profile.designation if profile else '',
                'phone': profile.phone if profile else '',
            },
        )

    activities = LoginActivity.objects.filter(user=request.user)[:15]
    pwd_form = AccountPasswordChangeForm(user=request.user)

    return render(
        request,
        'accounts/profile.html',
        {
            'profile': profile,
            'form': form,
            'pwd_form': pwd_form,
            'activities': activities,
            'active_nav': 'profile',
        },
    )


@login_required
@require_POST
def change_account_password_view(request):
    """Update the logged-in user's account login password."""
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    form = AccountPasswordChangeForm(request.POST, user=request.user)

    if form.is_valid():
        request.user.set_password(form.cleaned_data['new_password'])
        request.user.save(update_fields=['password'])
        update_session_auth_hash(request, request.user)
        msg = 'Account login password changed successfully.'
        if is_ajax:
            return JsonResponse({'ok': True, 'message': msg})
        messages.success(request, msg)
        return redirect('accounts:profile')

    if is_ajax:
        return JsonResponse({'ok': False, 'errors': form.errors}, status=400)
    messages.error(request, 'Unable to change password. Verify current password and try again.')
    return redirect('accounts:profile')
