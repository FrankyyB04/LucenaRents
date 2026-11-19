import builtins
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from properties.models import Property


class Conversation(models.Model):
    class DealStage(models.TextChoices):
        INQUIRY = 'INQUIRY', 'Inquiry Sent'
        DISCUSSING = 'DISCUSSING', 'Exchanging Replies'
        VIEWING_ARRANGED = 'VIEWING_ARRANGED', 'Viewing Arranged'
        DEAL_MADE = 'DEAL_MADE', "Deal's Made"
        CLOSED = 'CLOSED', 'Closed'

    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='conversations')
    renter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='renter_conversations')
    landlord = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='landlord_conversations')
    deal_stage = models.CharField(max_length=25, choices=DealStage.choices, default=DealStage.INQUIRY)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('property', 'renter')
        ordering = ['-updated_at']

    def __str__(self):
        return f"Chat: {self.renter.username} -> {self.landlord.username} ({self.property.title})"

    @builtins.property
    def last_message(self):
        return self.messages.order_by('-created_at').first()


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_messages')
    body = models.TextField(max_length=1500)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']


class ViewingRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending Approval'
        APPROVED = 'APPROVED', 'Approved'
        DECLINED = 'DECLINED', 'Declined'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'

    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='viewing_requests')
    renter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='viewing_requests')
    preferred_date = models.DateField()
    preferred_time = models.CharField(max_length=40)
    notes = models.TextField(max_length=600, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    landlord_note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class Review(models.Model):
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='reviews')
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='property_reviews')
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)], default=5)
    comment = models.TextField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('property', 'reviewer')
        ordering = ['-created_at']


class Notification(models.Model):
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=120)
    message = models.CharField(max_length=280)
    link = models.CharField(max_length=200, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class PropertyReport(models.Model):
    class Reason(models.TextChoices):
        SCAM = 'SCAM', 'Suspected Scam or Fake Listing'
        INACCURATE = 'INACCURATE', 'Inaccurate Rent, Photos, or Location'
        DUPLICATE = 'DUPLICATE', 'Duplicate Listing'
        OFFENSIVE = 'OFFENSIVE', 'Inappropriate Content'
        UNAVAILABLE = 'UNAVAILABLE', 'Already Occupied / Unresponsive Landlord'

    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Open for Admin Review'
        RESOLVED = 'RESOLVED', 'Resolved / Action Taken'
        DISMISSED = 'DISMISSED', 'Dismissed'

    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='reports')
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='submitted_reports')
    reason = models.CharField(max_length=25, choices=Reason.choices)
    details = models.TextField(max_length=1000)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    admin_notes = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class ContactMessage(models.Model):
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    full_name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=140)
    message = models.TextField(max_length=2000)
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
