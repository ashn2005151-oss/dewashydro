from datetime import date
from decimal import Decimal
from django import forms

from .models import RMItem


class RMItemForm(forms.ModelForm):
    """Validated form for adding/updating Raw Material & Consumable items."""

    class Meta:
        model = RMItem
        fields = [
            'item_name',
            'specification',
            'quantity',
            'unit',
            'supplier_name',
            'required_date',
            'received_date',
            'remarks',
        ]
        widgets = {
            'item_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. SS 304 Corrugated Hose'}),
            'specification': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Grade / Size / Spec'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': '0.01', 'step': '0.01'}),
            'unit': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nos / Mtr / Kg'}),
            'supplier_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Vendor / Supplier'}),
            'required_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'received_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'remarks': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Optional remarks'}),
        }

    def clean_item_name(self) -> str:
        val = (self.cleaned_data.get('item_name') or '').strip()
        if len(val) < 2:
            raise forms.ValidationError('RM / Consumable item name must be at least 2 characters.')
        return val

    def clean_specification(self) -> str:
        return (self.cleaned_data.get('specification') or '').strip()

    def clean_supplier_name(self) -> str:
        return (self.cleaned_data.get('supplier_name') or '').strip()

    def clean_remarks(self) -> str:
        return (self.cleaned_data.get('remarks') or '').strip()

    def clean_unit(self) -> str:
        val = (self.cleaned_data.get('unit') or '').strip()
        if not val:
            raise forms.ValidationError('Unit is required (e.g. Nos, Kg, Mtr).')
        return val

    def clean_quantity(self) -> Decimal:
        qty = self.cleaned_data.get('quantity')
        if qty is None or qty <= Decimal('0'):
            raise forms.ValidationError('Quantity must be greater than zero.')
        if qty > Decimal('10000000'):
            raise forms.ValidationError('Quantity exceeds the maximum allowed limit.')
        return qty

    def clean(self):
        cleaned = super().clean()
        for fname in ('required_date', 'received_date'):
            d = cleaned.get(fname)
            if isinstance(d, date) and (d.year < 2000 or d.year > 2100):
                self.add_error(fname, 'Please enter a valid year between 2000 and 2100.')
        return cleaned
