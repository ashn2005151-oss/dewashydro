from .services import get_or_create_profile


def sidebar_user_context(request):
    """Provide current user profile and last login/logout timestamps across templates."""
    if not getattr(request, 'user', None) or not request.user.is_authenticated:
        return {'sidebar_profile': None}
    return {'sidebar_profile': get_or_create_profile(request.user)}
