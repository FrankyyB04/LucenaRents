from decimal import Decimal
from django import forms
from django.core.exceptions import ValidationError
from accounts.validators import sanitize_plain_text, validate_ph_phone
from .models import Property, AMENITY_CHOICES
from .utils import validate_and_process_image


LUCENA_MIN_LAT = Decimal('13.885000')
LUCENA_MAX_LAT = Decimal('13.995000')
LUCENA_MIN_LNG = Decimal('121.555000')
LUCENA_MAX_LNG = Decimal('121.675000')


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput(attrs={'accept': 'image/jpeg,image/png,image/webp'}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            return [single_file_clean(d, initial) for d in data if d]
        return [single_file_clean(data, initial)] if data else []


class PropertyForm(forms.ModelForm):
    amenities = forms.MultipleChoiceField(
        choices=AMENITY_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Included Amenities & Features"
    )
    photos = MultipleFileField(
        required=False,
        label="Property Photos (Upload 1 to 8 high-resolution photos — JPG, PNG, or WEBP, max 5MB each)"
    )

    class Meta:
        model = Property
        fields = [
            'title', 'property_type', 'availability_status',
            'barangay', 'street_address', 'landmark',
            'latitude', 'longitude',
            'monthly_rent', 'security_deposit', 'advance_months',
            'bedrooms', 'bathrooms', 'max_occupants', 'floor_count', 'floor_area_sqm',
            'description', 'amenities', 'house_rules', 'contact_phone',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g., Modern 2BR Apartment near SM City Lucena'}),
            'street_address': forms.TextInput(attrs={'placeholder': 'House/Bldg No., Street Name, Subdivision'}),
            'landmark': forms.TextInput(attrs={'placeholder': 'e.g., 5 mins walk to MSEUF / Pacific Mall'}),
            'latitude': forms.NumberInput(attrs={'step': '0.000001', 'placeholder': '13.937300', 'readonly': 'readonly'}),
            'longitude': forms.NumberInput(attrs={'step': '0.000001', 'placeholder': '121.617400', 'readonly': 'readonly'}),
            'description': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Describe the space, ventilation, neighborhood safety, water/electricity setup, and proximity to transport...'}),
            'house_rules': forms.Textarea(attrs={'rows': 3, 'placeholder': 'e.g., Curfew hours, visitor policy, pet policy, quiet hours...'}),
            'contact_phone': forms.TextInput(attrs={
                'placeholder': '09171234567',
                'inputmode': 'numeric',
                'maxlength': '11',
                'data-numeric-only': 'true',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.amenities:
            self.initial['amenities'] = self.instance.amenities

    def clean_title(self):
        val = sanitize_plain_text(self.cleaned_data.get('title', ''))
        if len(val) < 6:
            raise ValidationError("Property title must be at least 6 characters long.")
        return val

    def clean_street_address(self):
        val = sanitize_plain_text(self.cleaned_data.get('street_address', ''))
        if len(val) < 5:
            raise ValidationError("Please provide a complete street address in Lucena City.")
        return val

    def clean_landmark(self):
        return sanitize_plain_text(self.cleaned_data.get('landmark', ''))

    def clean_description(self):
        val = sanitize_plain_text(self.cleaned_data.get('description', ''))
        if len(val) < 20:
            raise ValidationError("Please write a detailed description (at least 20 characters).")
        return val

    def clean_house_rules(self):
        return sanitize_plain_text(self.cleaned_data.get('house_rules', ''))

    def clean_contact_phone(self):
        raw = self.cleaned_data.get('contact_phone', '').strip()
        if not raw:
            return ''
        cleaned = validate_ph_phone(raw)
        return '0' + cleaned[3:] if cleaned.startswith('+63') else cleaned

    def clean_photos(self):
        files = self.cleaned_data.get('photos') or []
        if len(files) > 8:
            raise ValidationError("You can upload up to 8 photos at a time.")
        processed = []
        for f in files:
            processed.append(validate_and_process_image(f, max_width=1600))
        return processed

    def clean(self):
        cleaned_data = super().clean()
        lat = cleaned_data.get('latitude')
        lng = cleaned_data.get('longitude')
        if (lat is None) ^ (lng is None):
            raise ValidationError("Please pick both latitude and longitude on the Lucena City map.")
        if lat is not None and lng is not None:
            if not (LUCENA_MIN_LAT <= lat <= LUCENA_MAX_LAT and LUCENA_MIN_LNG <= lng <= LUCENA_MAX_LNG):
                raise ValidationError("Pinned map coordinates must be inside Lucena City, Quezon.")
        return cleaned_data
