import re
from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .models import User, LUCENA_BARANGAYS
from .validators import validate_ph_phone, sanitize_plain_text
from properties.utils import validate_and_process_image


RESERVED_USERNAMES = {
    'admin', 'administrator', 'root', 'system', 'support', 'staff',
    'lucenarents', 'moderator', 'help', 'api', 'null', 'undefined'
}

SIGNUP_ROLE_CHOICES = [
    (User.Role.RENTER, 'Renter — Find and rent homes in Lucena City'),
    (User.Role.LANDLORD, 'Landlord — List and manage rental properties'),
]


class SecureRegistrationForm(forms.ModelForm):
    role = forms.ChoiceField(
        choices=SIGNUP_ROLE_CHOICES,
        initial=User.Role.RENTER,
        widget=forms.RadioSelect,
        required=True,
        label="I am signing up as a"
    )
    first_name = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'placeholder': 'Juan', 'autocomplete': 'given-name'}))
    last_name = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'placeholder': 'Dela Cruz', 'autocomplete': 'family-name'}))
    username = forms.CharField(min_length=4, max_length=30, required=True, help_text="4–30 characters. Letters, numbers, and underscores only.", widget=forms.TextInput(attrs={'placeholder': 'juandelacruz', 'autocomplete': 'username'}))
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'placeholder': 'you@example.com', 'autocomplete': 'email'}))
    phone_number = forms.CharField(
        min_length=11,
        max_length=11,
        required=True,
        help_text="11-digit Philippine mobile number (e.g., 09171234567).",
        widget=forms.TextInput(attrs={
            'placeholder': '09171234567',
            'autocomplete': 'tel',
            'inputmode': 'numeric',
            'pattern': '[0-9]{11}',
            'maxlength': '11',
            'data-numeric-only': 'true',
        })
    )
    barangay = forms.ChoiceField(choices=LUCENA_BARANGAYS, required=True, label="Barangay in Lucena City")
    password = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Create a strong password (10+ chars)', 'autocomplete': 'new-password'}), required=True)
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Re-enter your password', 'autocomplete': 'new-password'}), required=True)
    terms_accepted = forms.BooleanField(required=True, error_messages={'required': 'You must agree to the LucenaRents Terms of Service and Privacy Policy.'})
    website_hp = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = User
        fields = ['role', 'first_name', 'last_name', 'username', 'email', 'phone_number', 'barangay', 'terms_accepted']

    def clean_role(self):
        role = self.cleaned_data.get('role')
        if role not in (User.Role.RENTER, User.Role.LANDLORD):
            raise ValidationError("Please choose either Renter or Landlord.")
        return role

    def clean_website_hp(self):
        hp = self.cleaned_data.get('website_hp')
        if hp:
            raise ValidationError("Automated registration blocked.")
        return hp

    def clean_first_name(self):
        val = sanitize_plain_text(self.cleaned_data.get('first_name', ''))
        if len(val) < 2 or not re.match(r"^[A-Za-zÀ-ÖØ-öø-ÿ\s\-'.]+$", val):
            raise ValidationError("Enter a valid first name (letters, spaces, and hyphens only).")
        return val.title()

    def clean_last_name(self):
        val = sanitize_plain_text(self.cleaned_data.get('last_name', ''))
        if len(val) < 2 or not re.match(r"^[A-Za-zÀ-ÖØ-öø-ÿ\s\-'.]+$", val):
            raise ValidationError("Enter a valid last name (letters, spaces, and hyphens only).")
        return val.title()

    def clean_username(self):
        username = self.cleaned_data.get('username', '').strip()
        if not re.match(r'^[a-zA-Z0-9_]{4,30}$', username):
            raise ValidationError("Username must be 4–30 characters and contain only letters, numbers, or underscores.")
        if username.lower() in RESERVED_USERNAMES:
            raise ValidationError("This username is reserved. Please choose another.")
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError("This username is already taken.")
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with this email address is already registered.")
        return email

    def clean_phone_number(self):
        cleaned = validate_ph_phone(self.cleaned_data.get('phone_number', ''))
        normalized = '0' + cleaned[3:] if cleaned.startswith('+63') else cleaned
        if User.objects.filter(phone_number=normalized).exists():
            raise ValidationError("This mobile number is already linked to an existing account.")
        return normalized

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')
        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', "Passwords do not match.")
        if password:
            temp_user = User(
                username=cleaned_data.get('username', ''),
                email=cleaned_data.get('email', ''),
                first_name=cleaned_data.get('first_name', ''),
                last_name=cleaned_data.get('last_name', ''),
            )
            try:
                validate_password(password, user=temp_user)
            except ValidationError as exc:
                self.add_error('password', exc)
        return cleaned_data


class SecureLoginForm(forms.Form):
    identifier = forms.CharField(max_length=150, label="Username or Email", widget=forms.TextInput(attrs={'placeholder': 'you@example.com or username', 'autocomplete': 'username'}))
    password = forms.CharField(label="Password", widget=forms.PasswordInput(attrs={'placeholder': 'Enter your password', 'autocomplete': 'current-password'}))


class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'phone_number', 'barangay', 'bio', 'avatar']
        widgets = {
            'phone_number': forms.TextInput(attrs={
                'placeholder': '09171234567',
                'autocomplete': 'tel',
                'inputmode': 'numeric',
                'pattern': '[0-9]{11}',
                'maxlength': '11',
                'data-numeric-only': 'true',
            }),
            'bio': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Tell renters or listers a little about yourself...'}),
        }

    def clean_first_name(self):
        val = sanitize_plain_text(self.cleaned_data.get('first_name', ''))
        if len(val) < 2:
            raise ValidationError("First name must be at least 2 characters.")
        return val.title()

    def clean_last_name(self):
        val = sanitize_plain_text(self.cleaned_data.get('last_name', ''))
        if len(val) < 2:
            raise ValidationError("Last name must be at least 2 characters.")
        return val.title()

    def clean_phone_number(self):
        cleaned = validate_ph_phone(self.cleaned_data.get('phone_number', ''))
        normalized = '0' + cleaned[3:] if cleaned.startswith('+63') else cleaned
        if User.objects.filter(phone_number=normalized).exclude(pk=self.instance.pk).exists():
            raise ValidationError("This mobile number is already used by another account.")
        return normalized

    def clean_bio(self):
        return sanitize_plain_text(self.cleaned_data.get('bio', ''))

    def clean_avatar(self):
        avatar = self.cleaned_data.get('avatar')
        if avatar and hasattr(avatar, 'content_type'):
            return validate_and_process_image(avatar, max_width=600)
        return avatar


class LandlordVerificationForm(forms.ModelForm):
    government_id_type = forms.ChoiceField(choices=User.IDType.choices, required=True, label="Valid Government ID or Barangay Permit Type")
    government_id_number = forms.CharField(max_length=60, required=True, label="ID / Permit Reference Number", widget=forms.TextInput(attrs={'placeholder': 'Enter ID or Permit Number'}))
    government_id_document = forms.ImageField(required=True, label="Upload Clear Photo of Valid ID / Ownership Proof (JPG, PNG, WEBP, max 5MB)")

    class Meta:
        model = User
        fields = ['government_id_type', 'government_id_number', 'government_id_document']

    def clean_government_id_number(self):
        val = sanitize_plain_text(self.cleaned_data.get('government_id_number', ''))
        if len(val) < 4:
            raise ValidationError("Please provide a valid ID or permit number.")
        return val.upper()

    def clean_government_id_document(self):
        doc = self.cleaned_data.get('government_id_document')
        if doc:
            return validate_and_process_image(doc, max_width=1400)
        return doc
