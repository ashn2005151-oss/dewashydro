from django.db import models


class ActionPasswordConfig(models.Model):
    """Stores hashed passwords for protected actions (Edit, Delete, Clear All)."""

    key = models.CharField(max_length=50, unique=True, default='edit_delete')
    password_hash = models.CharField(max_length=255)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'gfpl_action_password'

    def __str__(self) -> str:
        return f'ActionPasswordConfig({self.key})'
