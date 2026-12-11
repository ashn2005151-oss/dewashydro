from datetime import date
from decimal import Decimal
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from orders.models import SalesOrder


class RMItem(models.Model):
    """Raw Material / Consumable item monitored under a Sales Order."""

    sales_order = models.ForeignKey(
        SalesOrder,
        on_delete=models.CASCADE,
        related_name='rm_items',
    )
    item_name = models.CharField(max_length=200)
    specification = models.CharField(max_length=200, blank=True, default='')
    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('1.00'),
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    unit = models.CharField(max_length=30, default='Nos')
    supplier_name = models.CharField(max_length=200, blank=True, default='')
    required_date = models.DateField(null=True, blank=True, db_index=True)
    received_date = models.DateField(null=True, blank=True, db_index=True)
    remarks = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'gfpl_rm_items'
        ordering = ['required_date', 'id']

    def __str__(self) -> str:
        return f'{self.item_name} ({self.sales_order.sales_order_no})'

    def compute_status(self, ref_date: date | None = None) -> dict:
        """Compute RM status ('Received', 'Overdue', 'Pending') and delay days."""
        today = ref_date or timezone.localdate()

        if self.received_date is not None:
            delay_days = (
                max(0, (self.received_date - self.required_date).days)
                if self.required_date
                else 0
            )
            status = 'Received'
            badge_class = 'badge-info'
        elif self.required_date is not None and today > self.required_date:
            delay_days = (today - self.required_date).days
            status = 'Overdue'
            badge_class = 'badge-danger'
        else:
            delay_days = 0
            status = 'Pending'
            badge_class = 'badge-pending'

        return {
            'status': status,
            'delay_days': delay_days,
            'badge_class': badge_class,
        }
