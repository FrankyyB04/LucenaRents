import builtins
from django.conf import settings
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

    @builtins.property
    def last_message(self):
        return self.messages.order_by('-created_at').first()


class ChatMessage(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_chat_messages')
    body = models.TextField(max_length=2000)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']


class ViewingRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending Landlord Approval'
        ACCEPTED = 'ACCEPTED', 'Viewing / Reservation Accepted'
        DECLINED = 'DECLINED', 'Declined'
        COMPLETED = 'COMPLETED', 'Completed / Deal Made'
        CANCELLED = 'CANCELLED', 'Cancelled by Renter'

    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='viewing_requests')
    renter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='viewing_requests')
    preferred_date = models.DateField()
    preferred_time = models.TimeField()
    move_in_date = models.DateField(null=True, blank=True)
    occupants_count = models.PositiveSmallIntegerField(default=1)
    notes = models.TextField(max_length=800, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    landlord_note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']


class Notification(models.Model):
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=140)
    message = models.CharField(max_length=350)
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class PropertyReport(models.Model):
    class Reason(models.TextChoices):
        FAKE_LISTING = 'FAKE_LISTING', 'Fake or Misleading Listing'
        WRONG_PRICE = 'WRONG_PRICE', 'Inaccurate Price or Availability'
        INAPPROPRIATE = 'INAPPROPRIATE', 'Prohibited or Inappropriate Content'
        SCAM_SUSPECTED = 'SCAM_SUSPECTED', 'Suspected Fraud / Scam'
        OTHER = 'OTHER', 'Other Policy Violation'

    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='reports')
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='submitted_reports')
    reason = models.CharField(max_length=30, choices=Reason.choices, default=Reason.FAKE_LISTING)
    details = models.TextField(max_length=1000)
    is_resolved = models.BooleanField(default=False)
    admin_notes = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['is_resolved', '-created_at']


class ContactMessage(models.Model):
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField(max_length=120)
    email = models.EmailField()
    subject = models.CharField(max_length=160)
    message = models.TextField(max_length=2000)
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['is_resolved', '-created_at']
