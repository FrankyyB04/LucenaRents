from django import forms
from django.core.exceptions import ValidationError
from accounts.validators import sanitize_plain_text, validate_ph_phone
from .models import AMENITY_CHOICES, Property, PropertyReview
from .utils import validate_and_process_image


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.ImageField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput(attrs={
            'accept': 'image/jpeg,image/png,image/webp',
            'multiple': True,
            'id': 'id_photos_input',
        }))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            return [single_file_clean(d, initial) for d in data if d]
        if data:
            return [single_file_clean(data, initial)]
        return []


class PropertyListingForm(forms.ModelForm):
    amenities_selected = forms.MultipleChoiceField(
        choices=AMENITY_CHOICES, required=False, widget=forms.CheckboxSelectMultiple, label="Included Amenities & Utilities"
    )
    photos = MultipleImageField(required=False, label="Property Photos (Upload 1 to 10 photos — JPG, PNG, WEBP, max 5MB each)")

    class Meta:
        model = Property
        fields = [
            'title', 'property_type', 'barangay', 'street_address', 'landmarks',
            'monthly_rent', 'security_deposit', 'bedrooms', 'bathrooms', 'floors',
            'floor_area_sqm', 'max_occupants', 'contact_number', 'availability_status',
            'description', 'house_rules'
        ]
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g., Cozy 2-Bedroom Apartment near SM City Lucena'}),
            'street_address': forms.TextInput(attrs={'placeholder': 'House/Bldg No., Street Name, Subdivision'}),
            'landmarks': forms.TextInput(attrs={'placeholder': 'e.g., Walking distance to MSEUF / Pacific Mall'}),
            'monthly_rent': forms.NumberInput(attrs={'placeholder': '5500', 'step': '50'}),
            'security_deposit': forms.NumberInput(attrs={'placeholder': '5500', 'step': '50'}),
            'floor_area_sqm': forms.NumberInput(attrs={'placeholder': 'e.g., 38.5', 'step': '0.5'}),
            'contact_number': forms.TextInput(attrs={'placeholder': '09171234567'}),
            'description': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Describe rooms, ventilation, neighborhood safety, water/electricity setup...'}),
            'house_rules': forms.Textarea(attrs={'rows': 3, 'placeholder': 'e.g., Quiet hours after 10:00 PM, 1 month advance + 1 month deposit...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.amenities:
            self.fields['amenities_selected'].initial = self.instance.amenities_list

    def clean_title(self):
        val = sanitize_plain_text(self.cleaned_data.get('title', ''))
        if len(val) < 6:
            raise ValidationError("Please provide a descriptive listing title (at least 6 characters).")
        return val

    def clean_street_address(self):
        val = sanitize_plain_text(self.cleaned_data.get('street_address', ''))
        if len(val) < 4:
            raise ValidationError("Please enter the street address or purok/subdivision.")
        return val

    def clean_landmarks(self):
        return sanitize_plain_text(self.cleaned_data.get('landmarks', ''))

    def clean_description(self):
        val = sanitize_plain_text(self.cleaned_data.get('description', ''))
        if len(val) < 20:
            raise ValidationError("Please provide a helpful property description (at least 20 characters).")
        return val

    def clean_house_rules(self):
        return sanitize_plain_text(self.cleaned_data.get('house_rules', ''))

    def clean_contact_number(self):
        cleaned = validate_ph_phone(self.cleaned_data.get('contact_number', ''))
        return '0' + cleaned[3:] if cleaned.startswith('+63') else cleaned

    def clean_photos(self):
        files = self.cleaned_data.get('photos') or []
        if len(files) > 10:
            raise ValidationError("You can upload a maximum of 10 photos per submission.")
        return [validate_and_process_image(f, max_width=1600) for f in files]

    def clean(self):
        cleaned = super().clean()
        photos = cleaned.get('photos') or []
        existing_count = self.instance.images.count() if (self.instance and self.instance.pk) else 0
        if (existing_count + len(photos)) < 1:
            self.add_error('photos', "At least one property photo is required before publishing a listing.")
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        selected = self.cleaned_data.get('amenities_selected') or []
        instance.amenities = ', '.join(selected)
        if commit:
            instance.save()
        return instance


class PropertyReviewForm(forms.ModelForm):
    rating = forms.ChoiceField(
        choices=[(5, '5 - Excellent'), (4, '4 - Very Good'), (3, '3 - Good'), (2, '2 - Fair'), (1, '1 - Poor')],
        widget=forms.Select
    )

    class Meta:
        model = PropertyReview
        fields = ['rating', 'comment']
        widgets = {'comment': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Share your honest experience about this rental...'})}

    def clean_rating(self):
        return int(self.cleaned_data['rating'])

    def clean_comment(self):
        val = sanitize_plain_text(self.cleaned_data.get('comment', ''))
        if len(val) < 8:
            raise ValidationError("Please write at least 8 characters in your review.")
        return val
