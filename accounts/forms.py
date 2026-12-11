import re
from django import forms
from django.contrib.auth import get_user_model

User = get_user_model()
USERNAME_RE = re.compile(r'^[A-Za-z0-9_.-]{3,30}$')
PHONE_RE = re.compile(r'^[0-9+\-\s()]{7,20}$')


class LoginForm(forms.Form):
    """Validated sign-in form."""

    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter username',
            'autocomplete': 'username',
        }),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter password',
            'autocomplete': 'current-password',
        }),
    )

    def clean_username(self) -> str:
        val = (self.cleaned_data.get('username') or '').strip()
        if not val:
            raise forms.ValidationError('Username is required.')
        return val


class RegisterForm(forms.Form):
    """Validated user registration form for GFPL team members."""

    username = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. rakesh.sharma'}),
    )
    first_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First name'}),
    )
    last_name = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last name'}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'name@company.com'}),
    )
    department = forms.CharField(
        max_length=120,
        required=False,
        initial='Operations',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Production / PPC'}),
    )
    designation = forms.CharField(
        max_length=120,
        required=False,
        initial='Monitoring Coordinator',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Planning Engineer'}),
    )
    phone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91 9876543210'}),
    )
    password = forms.CharField(
        min_length=6,
        max_length=64,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Minimum 6 characters'}),
    )
    confirm_password = forms.CharField(
        min_length=6,
        max_length=64,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Re-enter password'}),
    )

    def clean_username(self) -> str:
        val = (self.cleaned_data.get('username') or '').strip()
        if not USERNAME_RE.match(val):
            raise forms.ValidationError(
                'Username must be 3-30 characters using only letters, digits, ., _, or -.'
            )
        if User.objects.filter(username__iexact=val).exists():
            raise forms.ValidationError('This username is already taken.')
        return val

    def clean_first_name(self) -> str:
        val = (self.cleaned_data.get('first_name') or '').strip()
        if len(val) < 2:
            raise forms.ValidationError('First name must be at least 2 characters.')
        return val

    def clean_email(self) -> str:
        val = (self.cleaned_data.get('email') or '').strip().lower()
        if User.objects.filter(email__iexact=val).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return val

    def clean_phone(self) -> str:
        val = (self.cleaned_data.get('phone') or '').strip()
        if val and not PHONE_RE.match(val):
            raise forms.ValidationError('Enter a valid phone number (7-20 digits/characters).')
        return val

    def clean(self):
        cleaned = super().clean()
        pwd = cleaned.get('password')
        conf = cleaned.get('confirm_password')
        if pwd and conf and pwd != conf:
            self.add_error('confirm_password', 'Password and confirmation do not match.')
        return cleaned


class ProfileUpdateForm(forms.Form):
    """Validated form for updating user profile metadata."""

    first_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First name'}),
    )
    last_name = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last name'}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'name@company.com'}),
    )
    department = forms.CharField(
        max_length=120,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Department'}),
    )
    designation = forms.CharField(
        max_length=120,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Designation'}),
    )
    phone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91 9876543210'}),
    )

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_first_name(self) -> str:
        val = (self.cleaned_data.get('first_name') or '').strip()
        if len(val) < 2:
            raise forms.ValidationError('First name must be at least 2 characters.')
        return val

    def clean_email(self) -> str:
        val = (self.cleaned_data.get('email') or '').strip().lower()
        qs = User.objects.filter(email__iexact=val)
        if self.user is not None:
            qs = qs.exclude(pk=self.user.pk)
        if qs.exists():
            raise forms.ValidationError('Another account is already using this email address.')
        return val

    def clean_phone(self) -> str:
        val = (self.cleaned_data.get('phone') or '').strip()
        if val and not PHONE_RE.match(val):
            raise forms.ValidationError('Enter a valid phone number (7-20 digits/characters).')
        return val


class AccountPasswordChangeForm(forms.Form):
    """Validated login password change form."""

    current_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Current login password'}),
    )
    new_password = forms.CharField(
        min_length=6,
        max_length=64,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Minimum 6 characters'}),
    )
    confirm_password = forms.CharField(
        min_length=6,
        max_length=64,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Re-enter new password'}),
    )

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_current_password(self) -> str:
        pwd = self.cleaned_data.get('current_password', '')
        if self.user is None or not self.user.check_password(pwd):
            raise forms.ValidationError('Current login password is incorrect.')
        return pwd

    def clean(self):
        cleaned = super().clean()
        cur = cleaned.get('current_password')
        nw = cleaned.get('new_password')
        conf = cleaned.get('confirm_password')
        if nw and conf and nw != conf:
            self.add_error('confirm_password', 'New password and confirmation do not match.')
        if cur and nw and cur == nw:
            self.add_error('new_password', 'New password must be different from your current password.')
        return cleaned
