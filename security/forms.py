from django import forms

from .services import verify_action_password


class ActionPasswordVerifyForm(forms.Form):
    """Validates the password required for protected edit, delete, or clear actions."""

    action_password = forms.CharField(
        label='Edit/Delete Password',
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Enter Edit/Delete password',
                'autocomplete': 'current-password',
            }
        ),
        error_messages={'required': 'Password is required for this action.'},
    )

    def clean_action_password(self):
        pwd = self.cleaned_data.get('action_password', '')
        if not verify_action_password(pwd):
            raise forms.ValidationError('Incorrect Edit/Delete password.')
        return pwd


class ChangePasswordForm(forms.Form):
    """Validates changing the Edit/Delete/Clear-All action password."""

    current_password = forms.CharField(
        label='Current Password',
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Enter current password',
                'autocomplete': 'current-password',
            }
        ),
    )
    new_password = forms.CharField(
        label='New Password',
        min_length=6,
        max_length=64,
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Minimum 6 characters',
                'autocomplete': 'new-password',
            }
        ),
    )
    confirm_password = forms.CharField(
        label='Confirm New Password',
        min_length=6,
        max_length=64,
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Re-enter new password',
                'autocomplete': 'new-password',
            }
        ),
    )

    def clean_current_password(self):
        pwd = self.cleaned_data.get('current_password', '')
        if not verify_action_password(pwd):
            raise forms.ValidationError('Current password is incorrect.')
        return pwd

    def clean(self):
        cleaned = super().clean()
        current_pwd = cleaned.get('current_password')
        new_pwd = cleaned.get('new_password')
        confirm_pwd = cleaned.get('confirm_password')

        if new_pwd and confirm_pwd and new_pwd != confirm_pwd:
            self.add_error('confirm_password', 'New password and confirmation do not match.')
        if current_pwd and new_pwd and current_pwd == new_pwd:
            self.add_error('new_password', 'New password must be different from the current password.')
        return cleaned
