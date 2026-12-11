import re
from datetime import date
from django import forms

from .models import SalesOrder

SO_PATTERN = re.compile(r'^[A-Za-z0-9][A-Za-z0-9\-/_. ]{0,49}$')


class SalesOrderForm(forms.ModelForm):
    """Validated Django ModelForm for creating and editing Sales Orders."""

    class Meta:
        model = SalesOrder
        fields = [
            'sales_order_no',
            'customer_name',
            'customer_po_ref',
            'part_no',
            'description',
            'order_qty',
            'order_date',
            'customer_req_dispatch_date',
            'actual_dispatch_date',
            'bom_target_date',
            'bom_actual_date',
            'clarification_target_date',
            'clarification_actual_date',
            'production_target_date',
            'production_actual_date',
            'testing_target_date',
            'testing_actual_date',
            'documentation_target_date',
            'documentation_actual_date',
            'dispatch_target_date',
            'dispatch_actual_date',
            'remarks',
        ]
        widgets = {
            'sales_order_no': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 915 or SO-2026-01'}),
            'customer_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. CHITTRANJAN RAILWAY'}),
            'customer_po_ref': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. PO 26-27/196 or ON MAIL'}),
            'part_no': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. PL NO 29610400'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Part / item description'}),
            'order_qty': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'step': 1}),
            'order_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'customer_req_dispatch_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'actual_dispatch_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'bom_target_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'bom_actual_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'clarification_target_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'clarification_actual_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'production_target_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'production_actual_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'testing_target_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'testing_actual_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'documentation_target_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'documentation_actual_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'dispatch_target_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'dispatch_actual_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'remarks': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Optional internal notes'}),
        }

    def _clean_required_text(self, field_name: str, label: str) -> str:
        val = (self.cleaned_data.get(field_name) or '').strip()
        if not val:
            raise forms.ValidationError(f'{label} cannot be blank.')
        return val

    def clean_sales_order_no(self) -> str:
        val = self._clean_required_text('sales_order_no', 'Sales Order No.')
        if not SO_PATTERN.match(val):
            raise forms.ValidationError(
                'Sales Order No. must start with a letter or digit and contain only letters, digits, spaces, -, /, _, or .'
            )
        return val

    def clean_customer_name(self) -> str:
        val = self._clean_required_text('customer_name', 'Customer Name')
        if len(val) < 2:
            raise forms.ValidationError('Customer Name must be at least 2 characters.')
        return val

    def clean_customer_po_ref(self) -> str:
        return (self.cleaned_data.get('customer_po_ref') or '').strip()

    def clean_part_no(self) -> str:
        return self._clean_required_text('part_no', 'Part No.')

    def clean_description(self) -> str:
        return self._clean_required_text('description', 'Description')

    def clean_remarks(self) -> str:
        return (self.cleaned_data.get('remarks') or '').strip()

    def clean_order_qty(self) -> int:
        qty = self.cleaned_data.get('order_qty')
        if qty is None or qty < 1:
            raise forms.ValidationError('Order quantity must be at least 1.')
        if qty > 10_000_000:
            raise forms.ValidationError('Order quantity exceeds the maximum allowed limit.')
        return qty

    def clean(self):
        cleaned = super().clean()
        order_date = cleaned.get('order_date')
        req_date = cleaned.get('customer_req_dispatch_date')

        # Synchronize actual_dispatch_date and dispatch_actual_date when only one is supplied
        actual_disp = cleaned.get('actual_dispatch_date')
        stage_disp_actual = cleaned.get('dispatch_actual_date')
        if actual_disp and not stage_disp_actual:
            cleaned['dispatch_actual_date'] = actual_disp
        elif stage_disp_actual and not actual_disp:
            cleaned['actual_dispatch_date'] = stage_disp_actual
        elif actual_disp and stage_disp_actual and actual_disp != stage_disp_actual:
            self.add_error(
                'dispatch_actual_date',
                'Dispatch Stage Actual Date must match Actual Dispatch Date when both are provided.',
            )

        # Synchronize customer_req_dispatch_date and dispatch_target_date if dispatch target omitted
        if req_date and not cleaned.get('dispatch_target_date'):
            cleaned['dispatch_target_date'] = req_date

        # Validate reasonable year bounds (2000..2100) and chronological order against order_date
        date_fields = [
            'order_date',
            'customer_req_dispatch_date',
            'actual_dispatch_date',
            'bom_target_date',
            'bom_actual_date',
            'clarification_target_date',
            'clarification_actual_date',
            'production_target_date',
            'production_actual_date',
            'testing_target_date',
            'testing_actual_date',
            'documentation_target_date',
            'documentation_actual_date',
            'dispatch_target_date',
            'dispatch_actual_date',
        ]
        for fname in date_fields:
            d = cleaned.get(fname)
            if isinstance(d, date) and (d.year < 2000 or d.year > 2100):
                self.add_error(fname, 'Please enter a valid year between 2000 and 2100.')

        if order_date:
            after_order_fields = [
                'customer_req_dispatch_date',
                'actual_dispatch_date',
                'bom_actual_date',
                'clarification_actual_date',
                'production_actual_date',
                'testing_actual_date',
                'documentation_actual_date',
                'dispatch_actual_date',
            ]
            for fname in after_order_fields:
                d = cleaned.get(fname)
                if d and d < order_date:
                    self.add_error(fname, 'Date cannot be earlier than the Order Date.')

        return cleaned
