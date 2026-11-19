from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from accounts.validators import sanitize_plain_text
from .models import ChatMessage, ContactMessage, PropertyReport, ViewingRequest


class InquiryStartForm(forms.Form):
    message = forms.CharField(max_length=2000, widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'Hi! Is this property still available?'}))

    def clean_message(self):
        val = sanitize_plain_text(self.cleaned_data.get('message', ''))
        if len(val) < 5:
            raise ValidationError("Please enter a brief inquiry message (at least 5 characters).")
        return val


class ChatReplyForm(forms.ModelForm):
    class Meta:
        model = ChatMessage
        fields = ['body']
        widgets = {'body': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Write your reply here...'})}

    def clean_body(self):
        val = sanitize_plain_text(self.cleaned_data.get('body', ''))
        if not val:
            raise ValidationError("Message cannot be empty.")
        return val


class ViewingRequestForm(forms.ModelForm):
    class Meta:
        model = ViewingRequest
        fields = ['preferred_date', 'preferred_time', 'move_in_date', 'occupants_count', 'notes']
        widgets = {
            'preferred_date': forms.DateInput(attrs={'type': 'date'}),
            'preferred_time': forms.TimeInput(attrs={'type': 'time'}),
            'move_in_date': forms.DateInput(attrs={'type': 'date'}),
            'occupants_count': forms.NumberInput(attrs={'min': 1, 'max': 20}),
            'notes': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Optional notes or questions...'}),
        }

    def clean_preferred_date(self):
        d = self.cleaned_data.get('preferred_date')
        if d and d < timezone.localdate():
            raise ValidationError("Viewing date cannot be in the past.")
        return d

    def clean_notes(self):
        return sanitize_plain_text(self.cleaned_data.get('notes', ''))


class PropertyReportForm(forms.ModelForm):
    class Meta:
        model = PropertyReport
        fields = ['reason', 'details']
        widgets = {'details': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Explain why this listing violates LucenaRents rules...'})}

    def clean_details(self):
        val = sanitize_plain_text(self.cleaned_data.get('details', ''))
        if len(val) < 10:
            raise ValidationError("Please provide at least 10 characters describing the issue.")
        return val


class ContactMessageForm(forms.ModelForm):
    company_hp = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = ContactMessage
        fields = ['name', 'email', 'subject', 'message']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Your Full Name'}),
            'email': forms.EmailInput(attrs={'placeholder': 'you@example.com'}),
            'subject': forms.TextInput(attrs={'placeholder': 'How can we help you?'}),
            'message': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Write your message for LucenaRents...'}),
        }

    def clean_company_hp(self):
        if self.cleaned_data.get('company_hp'):
            raise ValidationError("Spam submission blocked.")
        return ''

    def clean_name(self):
        return sanitize_plain_text(self.cleaned_data.get('name', ''))

    def clean_subject(self):
        return sanitize_plain_text(self.cleaned_data.get('subject', ''))

    def clean_message(self):
        val = sanitize_plain_text(self.cleaned_data.get('message', ''))
        if len(val) < 10:
            raise ValidationError("Please enter a message with at least 10 characters.")
        return val
