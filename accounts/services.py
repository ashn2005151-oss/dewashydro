from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, OperationalError, ProgrammingError
from django.utils import timezone

from .models import LoginActivity, UserProfile

User = get_user_model()


def get_or_create_profile(user) -> UserProfile | None:
    """Safely return or create a UserProfile for an authenticated user."""
    if not user or not user.is_authenticated:
        return None
    try:
        profile, _created = UserProfile.objects.get_or_create(user=user)
        return profile
    except (OperationalError, ProgrammingError):
        return None


def ensure_default_operator_exists() -> bool:
    """Seed an initial GFPL operator account if no users exist yet."""
    try:
        if User.objects.exists():
            return False
        user = User.objects.create_user(
            username='gfpl_admin',
            email='admin@gfpl.local',
            password=settings.GFPL_DEFAULT_ACTION_PASSWORD,
            first_name='GFPL',
            last_name='Administrator',
        )
        UserProfile.objects.get_or_create(
            user=user,
            defaults={
                'department': 'Production & Planning',
                'designation': 'Monitoring Lead',
            },
        )
        return True
    except (IntegrityError, OperationalError, ProgrammingError):
        return False


def _client_ip(request) -> str:
    xff = request.META.get('HTTP_X_FORWARDED_FOR', '')
    if xff:
        return xff.split(',')[0].strip()[:64]
    return (request.META.get('REMOTE_ADDR') or '')[:64]


def record_auth_event(request, user, event_type: str) -> None:
    """Record LOGIN or LOGOUT activity and update last_logout_at on logout."""
    if not user or not user.is_authenticated:
        return
    try:
        profile = get_or_create_profile(user)
        if event_type == LoginActivity.EVENT_LOGOUT and profile is not None:
            profile.last_logout_at = timezone.now()
            profile.save(update_fields=['last_logout_at', 'updated_at'])

        ua = (request.META.get('HTTP_USER_AGENT') or '')[:255]
        LoginActivity.objects.create(
            user=user,
            event_type=event_type,
            ip_address=_client_ip(request),
            user_agent=ua,
        )
    except (OperationalError, ProgrammingError):
        pass
