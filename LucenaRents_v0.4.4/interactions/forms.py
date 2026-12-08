from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from accounts.validators import sanitize_plain_text
from .models import ContactMessage, Message, PropertyReport, Review, UserReview, ViewingRequest


class MessageForm(forms.ModelForm):
    body = forms.CharField(
        max_length=1500,
        widget=forms.Textarea(attrs={'rows': 2, 'placeholder': 'Write a message...', 'required': True}),
        label=""
    )

    class Meta:
        model = Message
        fields = ['body']

    def clean_body(self):
        val = sanitize_plain_text(self.cleaned_data.get('body', ''))
        if not val:
            raise ValidationError("Message cannot be empty.")
        return val


class ViewingRequestForm(forms.ModelForm):
    TIME_SLOTS = [
        ('09:00 AM', '09:00 AM (Morning)'),
        ('10:30 AM', '10:30 AM (Morning)'),
        ('01:30 PM', '01:30 PM (Afternoon)'),
        ('03:00 PM', '03:00 PM (Afternoon)'),
        ('04:30 PM', '04:30 PM (Late Afternoon)'),
    ]

    preferred_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    preferred_time = forms.ChoiceField(choices=TIME_SLOTS)

    class Meta:
        model = ViewingRequest
        fields = ['preferred_date', 'preferred_time', 'notes']
        widgets = {'notes': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Optional questions for the viewing (e.g., parking, internet, move-in date)...'})}

    def clean_preferred_date(self):
        d = self.cleaned_data.get('preferred_date')
        if d and d < timezone.localdate():
            raise ValidationError("Please select today or a future date for your property viewing.")
        return d

    def clean_notes(self):
        return sanitize_plain_text(self.cleaned_data.get('notes', ''))


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'comment']
        widgets = {
            'rating': forms.Select(choices=[(5, '5 ★ — Excellent'), (4, '4 ★ — Very Good'), (3, '3 ★ — Good'), (2, '2 ★ — Fair'), (1, '1 ★ — Poor')]),
            'comment': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Share your experience with this property...'}),
        }

    def clean_comment(self):
        val = sanitize_plain_text(self.cleaned_data.get('comment', ''))
        if len(val) < 8:
            raise ValidationError("Please write at least 8 characters in your review.")
        return val


class UserReviewForm(forms.ModelForm):
    class Meta:
        model = UserReview
        fields = ['role_reviewed', 'rating', 'comment']
        widgets = {
            'role_reviewed': forms.Select(),
            'rating': forms.Select(choices=[
                (5, '5 ★ — Trustworthy & Responsive'),
                (4, '4 ★ — Very Good Experience'),
                (3, '3 ★ — Good / Smooth'),
                (2, '2 ★ — Needs Improvement'),
                (1, '1 ★ — Poor Experience'),
            ]),
            'comment': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Write honest feedback about communicating or renting with this member...'}),
        }

    def clean_comment(self):
        val = sanitize_plain_text(self.cleaned_data.get('comment', ''))
        if len(val) < 5:
            raise ValidationError("Please write at least 5 characters in your feedback.")
        return val


class PropertyReportForm(forms.ModelForm):
    class Meta:
        model = PropertyReport
        fields = ['reason', 'details']
        widgets = {'details': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Provide specific details so our admin team can investigate...'})}

    def clean_details(self):
        val = sanitize_plain_text(self.cleaned_data.get('details', ''))
        if len(val) < 10:
            raise ValidationError("Please explain the issue in at least 10 characters.")
        return val


class ContactMessageForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ['full_name', 'email', 'subject', 'message']
        widgets = {
            'full_name': forms.TextInput(attrs={'placeholder': 'Your full name'}),
            'email': forms.EmailInput(attrs={'placeholder': 'you@example.com'}),
            'subject': forms.TextInput(attrs={'placeholder': 'How can we help you?'}),
            'message': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Describe your question, verification inquiry, or feedback...'}),
        }

    def clean_full_name(self):
        val = sanitize_plain_text(self.cleaned_data.get('full_name', ''))
        if len(val) < 2:
            raise ValidationError("Enter your name.")
        return val

    def clean_subject(self):
        val = sanitize_plain_text(self.cleaned_data.get('subject', ''))
        if len(val) < 4:
            raise ValidationError("Enter a clear subject.")
        return val

    def clean_message(self):
        val = sanitize_plain_text(self.cleaned_data.get('message', ''))
        if len(val) < 10:
            raise ValidationError("Message must be at least 10 characters.")
        return val
