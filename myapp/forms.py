from django import forms
from django.contrib.auth.forms import UserCreationForm, PasswordChangeForm
from .models import CustomUser


class RegistrationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model  = CustomUser
        fields = ('username', 'first_name', 'last_name', 'email', 'mobile')

    username = forms.CharField(
        label='Username',
        widget=forms.TextInput(attrs={
            'class': 'reg-input', 'placeholder': 'Enter your username', 'id': 'id_username'
        })
    )
    first_name = forms.CharField(
        label='First Name',
        widget=forms.TextInput(attrs={
            'class': 'reg-input', 'placeholder': 'Enter your first name', 'id': 'id_first_name'
        })
    )
    last_name = forms.CharField(
        label='Last Name',
        widget=forms.TextInput(attrs={
            'class': 'reg-input', 'placeholder': 'Enter your last name', 'id': 'id_last_name'
        })
    )
    email = forms.EmailField(
        label='Email Address',
        widget=forms.EmailInput(attrs={
            'class': 'reg-input', 'placeholder': 'you@example.com', 'id': 'id_email'
        })
    )
    mobile = forms.CharField(
        label='Mobile Number',
        widget=forms.TextInput(attrs={
            'class': 'reg-input', 'placeholder': '+91 98765 43210', 'id': 'id_mobile'
        })
    )
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'class': 'reg-input', 'placeholder': 'Create a strong password', 'id': 'id_password1'
        })
    )
    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={
            'class': 'reg-input', 'placeholder': 'Repeat your password', 'id': 'id_password2'
        })
    )


class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model  = CustomUser
        fields = ('username', 'first_name', 'last_name', 'email', 'mobile')
        widgets = {
            'username':   forms.TextInput(attrs={'class': 'reg-input'}),
            'first_name': forms.TextInput(attrs={'class': 'reg-input'}),
            'last_name':  forms.TextInput(attrs={'class': 'reg-input'}),
            'email':      forms.EmailInput(attrs={'class': 'reg-input'}),
            'mobile':     forms.TextInput(attrs={'class': 'reg-input'}),
        }


class CustomPasswordChangeForm(PasswordChangeForm):
    old_password = forms.CharField(
        label='Current Password',
        widget=forms.PasswordInput(attrs={
            'class': 'reg-input', 'id': 'id_cur_pw', 'placeholder': 'Enter current password'
        })
    )
    new_password1 = forms.CharField(
        label='New Password',
        widget=forms.PasswordInput(attrs={
            'class': 'reg-input', 'id': 'id_new_pw1', 'placeholder': 'Create new password'
        })
    )
    new_password2 = forms.CharField(
        label='Confirm New Password',
        widget=forms.PasswordInput(attrs={
            'class': 'reg-input', 'id': 'id_new_pw2', 'placeholder': 'Repeat new password'
        })
    )