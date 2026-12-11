from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    """Extended profile and logout tracking for GFPL portal users."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    department = models.CharField(max_length=120, blank=True, default='Operations')
    designation = models.CharField(max_length=120, blank=True, default='Monitoring Coordinator')
    phone = models.CharField(max_length=30, blank=True, default='')
    last_logout_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'gfpl_user_profiles'

    def __str__(self) -> str:
        return f'Profile({self.user.username})'


class LoginActivity(models.Model):
    """Audit trail of user login and logout timestamps."""

    EVENT_LOGIN = 'LOGIN'
    EVENT_LOGOUT = 'LOGOUT'
    EVENT_CHOICES = [
        (EVENT_LOGIN, 'Login'),
        (EVENT_LOGOUT, 'Logout'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='login_activities',
    )
    event_type = models.CharField(max_length=10, choices=EVENT_CHOICES)
    ip_address = models.CharField(max_length=64, blank=True, default='')
    user_agent = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'gfpl_login_activity'
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f'{self.user.username} - {self.event_type} @ {self.created_at}'
