from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.db import OperationalError, ProgrammingError

from .models import ActionPasswordConfig

ACTION_KEY = 'edit_delete'


def get_or_init_action_password() -> ActionPasswordConfig | None:
    """Return the protected-action password config, seeding default if missing."""
    try:
        config, created = ActionPasswordConfig.objects.get_or_create(
            key=ACTION_KEY,
            defaults={
                'password_hash': make_password(settings.GFPL_DEFAULT_ACTION_PASSWORD)
            },
        )
        if not config.password_hash:
            config.password_hash = make_password(settings.GFPL_DEFAULT_ACTION_PASSWORD)
            config.save(update_fields=['password_hash', 'updated_at'])
        return config
    except (OperationalError, ProgrammingError):
        return None


def verify_action_password(raw_password: str) -> bool:
    """Verify a raw password against the stored edit/delete password hash."""
    if not raw_password:
        return False
    config = get_or_init_action_password()
    if config is None:
        return False
    return check_password(raw_password, config.password_hash)


def change_action_password(current_password: str, new_password: str) -> tuple[bool, str]:
    """Update the edit/delete/clear-all password after verifying the current one."""
    if not verify_action_password(current_password):
        return False, 'Current password is incorrect.'
    if len(new_password) < 6:
        return False, 'New password must be at least 6 characters long.'
    if current_password == new_password:
        return False, 'New password must differ from the current password.'

    config = get_or_init_action_password()
    if config is None:
        return False, 'Database is not initialized. Run migrations first.'

    config.password_hash = make_password(new_password)
    config.save(update_fields=['password_hash', 'updated_at'])
    return True, 'Edit/Delete password updated successfully.'
