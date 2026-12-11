from django.core.validators import MinValueValidator
from django.db import models


class SalesOrder(models.Model):
    """Sales Order with end-to-end stage target/actual dates for monitoring."""

    sales_order_no = models.CharField(max_length=50, db_index=True)
    customer_name = models.CharField(max_length=200, db_index=True)
    customer_po_ref = models.CharField(max_length=150, blank=True, default='')
    part_no = models.CharField(max_length=100, db_index=True)
    description = models.TextField()
    order_qty = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])

    order_date = models.DateField(null=True, blank=True)
    customer_req_dispatch_date = models.DateField(null=True, blank=True, db_index=True)
    actual_dispatch_date = models.DateField(null=True, blank=True, db_index=True)

    # 6 Process Stages
    bom_target_date = models.DateField(null=True, blank=True)
    bom_actual_date = models.DateField(null=True, blank=True)

    clarification_target_date = models.DateField(null=True, blank=True)
    clarification_actual_date = models.DateField(null=True, blank=True)

    production_target_date = models.DateField(null=True, blank=True)
    production_actual_date = models.DateField(null=True, blank=True)

    testing_target_date = models.DateField(null=True, blank=True)
    testing_actual_date = models.DateField(null=True, blank=True)

    documentation_target_date = models.DateField(null=True, blank=True)
    documentation_actual_date = models.DateField(null=True, blank=True)

    dispatch_target_date = models.DateField(null=True, blank=True)
    dispatch_actual_date = models.DateField(null=True, blank=True)

    remarks = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'gfpl_sales_orders'
        ordering = ['-id']
        indexes = [
            models.Index(fields=['sales_order_no', 'part_no'], name='idx_so_part'),
            models.Index(fields=['customer_name'], name='idx_customer_name'),
        ]

    def __str__(self) -> str:
        return f'SO {self.sales_order_no} - {self.customer_name} ({self.part_no})'

    @property
    def effective_actual_dispatch_date(self):
        """Return actual dispatch date from main dispatch field or dispatch stage."""
        return self.actual_dispatch_date or self.dispatch_actual_date
